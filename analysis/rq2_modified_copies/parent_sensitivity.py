"""Parent-rule sensitivity (run on the 48% slice; rerun changes the numbers).
Static text analysis only; nothing from the dataset is executed.
Usage: python parent_sensitivity.py [step ...]   (no args runs every step, in order)
Steps: rq2_parent_robust, rq2_earliest_evidence
"""
import sys


def rq2_parent_robust():
    """RQ2 parent-rule robustness (thr=0.6). Static text only."""
    import re, sys, math
    from pathlib import Path
    import pandas as pd

    ROOT = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(ROOT / "src"))
    from gitskills.db import connect
    OUT = ROOT / "results" / "rq2_modified_copies"
    TOP_N, RAND_N, MIN_REPOS_RAND, THR = 100, 100, 5, 0.6

    URL = re.compile(r"https?://[^\s)>\]\"'`]+")
    GH = re.compile(r"github\.com/([\w.-]+/[\w.-]+)", re.I)
    PROV = re.compile(r"\b(source|upstream|origin|original|adapted|based on|licen[sc]e|author|repository|repo|homepage|credit|copyright|via|curated by)\b", re.I)
    DOWNLOAD = re.compile(r"\b(curl|wget)\b|Invoke-WebRequest|\bgit\s+clone\b")
    INSTALL = re.compile(r"\b(pip3?|npm|pnpm|yarn|apt(-get)?|brew|cargo|gem|choco)\s+(install|add)\b|\bnpx\s+(-y|--yes|skills\s+add)\b|\bgo\s+(install|get)\b")
    SHELL = re.compile(r"\|\s*(ba)?sh\b|\bsudo\s|\bchmod\s|\beval\s|\brm\s+-")

    def lines(t): return {l.strip() for l in (t or "").splitlines() if l.strip()}
    def jac(a, b): return len(a & b) / len(a | b) if a | b else 1.0
    def code_lines(t):
        out, fence = set(), False
        for l in (t or "").splitlines():
            s = l.strip()
            if s.startswith("```"): fence = not fence; continue
            if s and (fence or "`" in s or s.startswith("$ ")): out.add(s)
        return out
    def cmd_flag(parent, copy):
        added = lines(copy) - lines(parent); code = added & code_lines(copy)
        return bool(any(DOWNLOAD.search(l) for l in added) or any(INSTALL.search(l) for l in code)
                    or any(SHELL.search(l) for l in code))

    con = connect()
    con.execute("""CREATE TEMP TABLE sha_info AS
      SELECT a.file_sha, count(DISTINCT a.repo_full_name) n_repos,
             min(try_cast(a.first_commit_at AS TIMESTAMPTZ)) fc,
             min(try_cast(r.created_at AS TIMESTAMPTZ)) rc
      FROM artifacts a LEFT JOIN repos r ON r.full_name = a.repo_full_name
      WHERE a.file_sha IS NOT NULL GROUP BY 1""")
    base = con.sql("""SELECT s.file_sha, s.n_repos, any_value(a.name) name FROM sha_info s
      JOIN artifacts a USING (file_sha)
      WHERE a.content_fetched=1 AND a.content IS NOT NULL AND a.name IS NOT NULL GROUP BY 1,2""").df()
    top = base.sort_values("n_repos", ascending=False).head(TOP_N).assign(pop="top")
    rest = base[(base.n_repos >= MIN_REPOS_RAND) & ~base.file_sha.isin(top.file_sha)]
    rand = rest.sample(min(RAND_N, len(rest)), random_state=0).assign(pop="random")
    targets = pd.concat([top, rand])

    res = []   # one row per (pop, rule, group)
    for _, g in targets.iterrows():
        c = con.execute("""SELECT a.repo_full_name, a.file_sha, a.content, s.n_repos, s.fc
            FROM artifacts a JOIN sha_info s USING (file_sha)
            WHERE a.name=? AND a.content_fetched=1 AND a.content IS NOT NULL""", [g["name"]]).df()
        c = c.drop_duplicates("file_sha").reset_index(drop=True)
        c["lines"] = c.content.map(lines)
        anchor = c[c.file_sha == g.file_sha].iloc[0]
        cl = c[(c.file_sha == g.file_sha) | (c.lines.map(lambda s: jac(anchor.lines, s)) >= THR)].reset_index(drop=True)
        if len(cl) < 2: continue
        parents = {}
        parents["most_copied"] = cl.sort_values("n_repos", ascending=False).iloc[0]
        dated = cl.dropna(subset=["fc"])
        if len(dated): parents["earliest_commit"] = dated.sort_values("fc").iloc[0]
        sizes = len(cl)
        sim = [sum(jac(a, b) for b in cl.lines) for a in cl.lines]
        parents["medoid"] = cl.iloc[max(range(sizes), key=lambda i: sim[i])]
        # provenance: most-cited GitHub slug among members' text that is itself a member repo
        cited = {}
        for t in cl.content:
            for l in (t or "").splitlines():
                if PROV.search(l):
                    for s in GH.findall(l): cited[s.lower()] = cited.get(s.lower(), 0) + 1
        members = {r.lower(): i for i, r in enumerate(cl.repo_full_name)}
        hits = [(n, s) for s, n in cited.items() if s in members]
        if hits: parents["cited_origin"] = cl.iloc[members[max(hits)[1]]]
        for rule, p in parents.items():
            for _, m in cl[cl.file_sha != p.file_sha].iterrows():
                res.append({"pop": g["pop"], "rule": rule, "name": g["name"], "parent_sha": p.file_sha,
                            "flag": cmd_flag(p.content, m.content)})

    df = pd.DataFrame(res); df.to_csv(OUT / "parent_robust_rows.csv", index=False)

    def wilson(k, n, z=1.96):
        if n == 0: return (float("nan"),) * 2
        p = k/n; d = 1+z*z/n; c = p+z*z/(2*n); h = z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))
        return round((c-h)/d, 4), round((c+h)/d, 4)
    rows = []
    for (pop, rule), d in df.groupby(["pop", "rule"]):
        k, n = int(d.flag.sum()), len(d)
        rows.append({"pop": pop, "rule": rule, "groups_resolved": d.name.nunique(), "variants": n,
                     "flags": k, "rate": round(k/n, 4), "ci": wilson(k, n)})
    tab = pd.DataFrame(rows); pd.set_option("display.width", 200)
    print(tab.to_string(index=False)); tab.to_csv(OUT / "parent_robust_summary.csv", index=False)

    # how often do rules pick the same parent as most_copied?
    pv = df.drop_duplicates(["pop", "rule", "name", "parent_sha"]).pivot_table(
        index=["pop", "name"], columns="rule", values="parent_sha", aggfunc="first")
    for r in [c for c in pv.columns if c != "most_copied"]:
        ok = pv[[r, "most_copied"]].dropna()
        print(f"{r}: resolved {len(ok)} groups, same parent as most_copied in {(ok[r]==ok['most_copied']).mean():.0%}")


def rq2_earliest_evidence():
    """Evidence for earliest_commit command flags (thr=0.6) + medoid/most_copied agreement. Static text only."""
    import re, sys
    from pathlib import Path
    import pandas as pd

    ROOT = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(ROOT / "src"))
    from gitskills.db import connect
    OUT = ROOT / "results" / "rq2_modified_copies"
    TOP_N, RAND_N, MIN_REPOS_RAND, THR = 100, 100, 5, 0.6

    DOWNLOAD = re.compile(r"\b(curl|wget)\b|Invoke-WebRequest|\bgit\s+clone\b")
    INSTALL = re.compile(r"\b(pip3?|npm|pnpm|yarn|apt(-get)?|brew|cargo|gem|choco)\s+(install|add)\b|\bnpx\s+(-y|--yes|skills\s+add)\b|\bgo\s+(install|get)\b")
    SHELL = re.compile(r"\|\s*(ba)?sh\b|\bsudo\s|\bchmod\s|\beval\s|\brm\s+-")

    def lines(t): return {l.strip() for l in (t or "").splitlines() if l.strip()}
    def jac(a, b): return len(a & b) / len(a | b) if a | b else 1.0
    def code_lines(t):
        out, fence = set(), False
        for l in (t or "").splitlines():
            s = l.strip()
            if s.startswith("```"): fence = not fence; continue
            if s and (fence or "`" in s or s.startswith("$ ")): out.add(s)
        return out
    def cmd_lines(parent, copy):
        added = lines(copy) - lines(parent); code = added & code_lines(copy)
        return sorted({l for l in added if DOWNLOAD.search(l)} |
                      {l for l in code if INSTALL.search(l) or SHELL.search(l)})

    # --- part 1: medoid vs most_copied agreement (from saved rows) ---
    r = pd.read_csv(OUT / "parent_robust_rows.csv")
    pv = r.drop_duplicates(["pop", "rule", "name", "parent_sha"]).pivot_table(
        index=["pop", "name"], columns="rule", values="parent_sha", aggfunc="first")
    ok = pv[["medoid", "most_copied"]].dropna()
    print(f"medoid == most_copied parent in {(ok.medoid == ok.most_copied).mean():.0%} of {len(ok)} groups")
    fl = r[r.flag].groupby(["pop", "rule"]).name.nunique()
    print("groups with >=1 flag per rule:\n", fl.to_string(), "\n")

    # --- part 2: evidence for earliest_commit flags ---
    con = connect()
    con.execute("""CREATE TEMP TABLE sha_info AS
      SELECT a.file_sha, count(DISTINCT a.repo_full_name) n_repos,
             min(try_cast(a.first_commit_at AS TIMESTAMPTZ)) fc
      FROM artifacts a WHERE a.file_sha IS NOT NULL GROUP BY 1""")
    base = con.sql("""SELECT s.file_sha, s.n_repos, any_value(a.name) name FROM sha_info s
      JOIN artifacts a USING (file_sha)
      WHERE a.content_fetched=1 AND a.content IS NOT NULL AND a.name IS NOT NULL GROUP BY 1,2""").df()
    top = base.sort_values("n_repos", ascending=False).head(TOP_N).assign(pop="top")
    rest = base[(base.n_repos >= MIN_REPOS_RAND) & ~base.file_sha.isin(top.file_sha)]
    rand = rest.sample(min(RAND_N, len(rest)), random_state=0).assign(pop="random")

    ev = []
    for _, g in pd.concat([top, rand]).iterrows():
        c = con.execute("""SELECT a.repo_full_name, a.file_sha, a.content, s.n_repos, s.fc
            FROM artifacts a JOIN sha_info s USING (file_sha)
            WHERE a.name=? AND a.content_fetched=1 AND a.content IS NOT NULL""", [g["name"]]).df()
        c = c.drop_duplicates("file_sha").reset_index(drop=True)
        c["lines"] = c.content.map(lines)
        anchor = c[c.file_sha == g.file_sha].iloc[0]
        cl = c[(c.file_sha == g.file_sha) | (c.lines.map(lambda s: jac(anchor.lines, s)) >= THR)]
        dated = cl.dropna(subset=["fc"])
        if dated.empty: continue
        p = dated.sort_values("fc").iloc[0]
        for _, m in cl[cl.file_sha != p.file_sha].iterrows():
            for l in cmd_lines(p.content, m.content):
                ev.append({"pop": g["pop"], "name": g["name"], "parent_repo": p.repo_full_name,
                           "parent_n_repos": int(p.n_repos), "copy_repo": m.repo_full_name, "line": l[:200]})

    e = pd.DataFrame(ev)
    e.to_csv(OUT / "earliest_commit_evidence.csv", index=False)
    u = e.groupby(["pop", "name", "line"]).agg(variants=("copy_repo", "nunique"),
            parent=("parent_repo", "first"), parent_n_repos=("parent_n_repos", "first"),
            example=("copy_repo", "first")).reset_index().sort_values("variants", ascending=False)
    print(f"{len(e)} flagged (variant,line) rows -> {len(u)} unique (name,line) pairs\n")
    for i, x in enumerate(u.itertuples(), 1):
        print(f"[{i}] {x.pop} | {x.name} | in {x.variants} variants | parent={x.parent} (copies={x.parent_n_repos}) | ex={x.example}")
        print("    +", x.line)


STEPS = {"rq2_parent_robust": rq2_parent_robust, "rq2_earliest_evidence": rq2_earliest_evidence}

if __name__ == "__main__":
    for k in (sys.argv[1:] or list(STEPS)):
        print(f"\n##### {k} #####")
        STEPS[k]()
