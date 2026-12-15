"""RQ2 full run: top-copied vs random-sample contents, threshold sensitivity, stats.
Static text analysis only. Nothing from the dataset is ever executed."""
import re, sys, math
from pathlib import Path
import pandas as pd
from scipy.stats import fisher_exact

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gitskills.db import connect

TOP_N, RAND_N, MIN_REPOS_RAND = 100, 100, 5
THRESHOLDS = [0.5, 0.6, 0.8]
MAIN_THR = 0.6
OUT = ROOT / "results" / "rq2_modified_copies"; OUT.mkdir(parents=True, exist_ok=True)

URL = re.compile(r"https?://[^\s)>\]\"'`]+")
PROV = re.compile(r"\b(source|upstream|origin|original|adapted|based on|licen[sc]e|author|repository|repo|homepage|credit|copyright|via|curated by)\b", re.I)
DOWNLOAD = re.compile(r"\b(curl|wget)\b|Invoke-WebRequest|\bgit\s+clone\b")
INSTALL = re.compile(r"\b(pip3?|npm|pnpm|yarn|apt(-get)?|brew|cargo|gem|choco)\s+(install|add)\b|\bnpx\s+(-y|--yes|skills\s+add)\b|\bgo\s+(install|get)\b")
SHELL = re.compile(r"\|\s*(ba)?sh\b|\bsudo\s|\bchmod\s|\beval\s|\brm\s+-")

def lines(t): return {l.strip() for l in (t or "").splitlines() if l.strip()}
def jaccard(a, b): return len(a & b) / len(a | b) if a | b else 1.0

def code_lines(t):
    out, fence = set(), False
    for l in (t or "").splitlines():
        s = l.strip()
        if s.startswith("```"): fence = not fence; continue
        if s and (fence or "`" in s or s.startswith("$ ")): out.add(s)
    return out

def flags(parent, copy):
    added = lines(copy) - lines(parent)
    code = added & code_lines(copy)
    pu = set(URL.findall(parent or ""))
    new_urls = sorted({u for l in added if not PROV.search(l) for u in URL.findall(l)} - pu)
    f = {"n_added": len(added), "new_urls": new_urls,
         "download": sorted(l for l in added if DOWNLOAD.search(l))[:3],
         "install": sorted(l for l in code if INSTALL.search(l))[:3],
         "shell": sorted(l for l in code if SHELL.search(l))[:3]}
    f["cmd_flag"] = bool(f["download"] or f["install"] or f["shell"])
    f["url_flag"] = bool(new_urls)
    return f

con = connect()
con.execute("""CREATE TEMP TABLE sha_info AS
  SELECT a.file_sha, count(DISTINCT a.repo_full_name) n_repos,
         min(try_cast(a.first_commit_at AS TIMESTAMPTZ)) fc,
         min(try_cast(r.created_at AS TIMESTAMPTZ)) rc
  FROM artifacts a LEFT JOIN repos r ON r.full_name = a.repo_full_name
  WHERE a.file_sha IS NOT NULL GROUP BY 1""")

base = con.sql("""SELECT s.file_sha, s.n_repos, any_value(a.name) name
  FROM sha_info s JOIN artifacts a USING (file_sha)
  WHERE a.content_fetched=1 AND a.content IS NOT NULL AND a.name IS NOT NULL
  GROUP BY 1,2""").df()
top = base.sort_values("n_repos", ascending=False).head(TOP_N).assign(pop="top")
rest = base[(base.n_repos >= MIN_REPOS_RAND) & ~base.file_sha.isin(top.file_sha)]
rand = rest.sample(min(RAND_N, len(rest)), random_state=0).assign(pop="random")
targets = pd.concat([top, rand])

cache = {}
def cands(name):
    if name not in cache:
        c = con.execute("""SELECT a.repo_full_name, a.path, a.file_sha, a.content, s.n_repos, s.fc, s.rc
            FROM artifacts a JOIN sha_info s USING (file_sha)
            WHERE a.name=? AND a.content_fetched=1 AND a.content IS NOT NULL""", [name]).df()
        c = c.drop_duplicates("file_sha")
        c["date"] = c.fc.where(c.fc.notna(), c.rc)
        c["date_src"] = ["commit" if pd.notna(x) else ("repo_created" if pd.notna(y) else "none") for x, y in zip(c.fc, c.rc)]
        c["lines"] = c.content.map(lines)
        cache[name] = c
    return cache[name]

rows, groups = [], []
for _, g in targets.iterrows():
    cache.clear()
    c = cands(g["name"])
    anchor = c[c.file_sha == g.file_sha].iloc[0]
    jac = c.lines.map(lambda s: jaccard(anchor.lines, s))
    for thr in THRESHOLDS:
        cl = c[(c.file_sha == g.file_sha) | (jac >= thr)]
        dated = cl[cl.date_src != "none"]
        if dated.empty: parent, rule = cl.sort_values("n_repos", ascending=False).iloc[0], "most_copied"
        else: parent = dated.sort_values("date").iloc[0]; rule = parent.date_src
        uncertain = rule != "commit"
        mod = cl[cl.file_sha != parent.file_sha]
        groups.append({"pop": g["pop"], "thr": thr, "name": g["name"], "anchor_repos": int(g.n_repos),
                       "variants": len(cl), "modified": len(mod), "parent_rule": rule})
        for _, m in mod.iterrows():
            rows.append({"pop": g["pop"], "thr": thr, "name": g["name"], "uncertain_parent": uncertain,
                         "parent_rule": rule, "parent_repo": parent.repo_full_name, "copy_repo": m.repo_full_name,
                         "copy_path": m.path, "n_repos": int(m.n_repos), **flags(parent.content, m.content)})

pd.DataFrame(groups).to_csv(OUT / "full_groups.csv", index=False)
df = pd.DataFrame(rows); df.to_csv(OUT / "full_flags.csv", index=False)

def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = k / n; d = 1 + z*z/n; c = p + z*z/(2*n); h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return round((c-h)/d, 4), round((c+h)/d, 4)

def summ(d):
    n = len(d); k = int(d.cmd_flag.sum()); lo, hi = wilson(k, n)
    return pd.Series({"groups": d.groupby("name").ngroups, "modified": n, "cmd_flag": k,
                      "cmd_rate": round(k/n, 4) if n else None, "ci_lo": lo, "ci_hi": hi,
                      "url_flag": int(d.url_flag.sum()), "uncertain_frac": round(d.uncertain_parent.mean(), 2) if n else None})

pd.set_option("display.width", 220); pd.set_option("display.max_columns", 20)
tab = df.groupby(["pop", "thr"]).apply(summ); print(tab); tab.to_csv(OUT / "full_summary.csv")
print("\nCertain-parent only:\n", df[~df.uncertain_parent].groupby(["pop", "thr"]).apply(summ))

m = df[df.thr == MAIN_THR]; t, r = m[m["pop"] == "top"], m[m["pop"] == "random"]
if len(t) and len(r):
    table = [[int(t.cmd_flag.sum()), int((~t.cmd_flag).sum())], [int(r.cmd_flag.sum()), int((~r.cmd_flag).sum())]]
    print("\nFisher exact, top vs random (cmd_flag, thr=%.1f):" % MAIN_THR, fisher_exact(table))

# validation sample: all cmd flags up to 40, from the main threshold
val = m[m.cmd_flag].sample(min(40, int(m.cmd_flag.sum())), random_state=0) if m.cmd_flag.any() else m.head(0)
val.to_csv(OUT / "full_validation_sample.csv", index=False)
print(f"\nWrote results to {OUT}")