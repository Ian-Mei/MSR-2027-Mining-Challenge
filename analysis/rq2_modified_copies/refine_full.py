"""RQ2 refinements (thr=0.6): dedupe flagged lines, exclude benchmark repos, print spot-check context.
Static text only. Nothing from the dataset is ever executed."""
import ast, math, re, sys
from pathlib import Path
import pandas as pd
from scipy.stats import fisher_exact

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gitskills.db import connect

OUT = ROOT / "results" / "rq2_modified_copies"
BENCH = re.compile(r"malskill", re.I)

df = pd.read_csv(OUT / "full_flags.csv")
for c in ["download", "install", "shell"]:
    df[c] = df[c].apply(lambda s: ast.literal_eval(s) if isinstance(s, str) else [])
m = df[df.thr == 0.6].copy()
m["bench"] = m.copy_repo.str.contains(BENCH) | m.parent_repo.str.contains(BENCH)
m["lines"] = m.download + m.install + m.shell

def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = k / n; d = 1 + z*z/n; c = p + z*z/(2*n); h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return round((c-h)/d, 4), round((c+h)/d, 4)

print("Repos matched by benchmark filter (check none are legitimate):")
print(m[m.bench].groupby("copy_repo").size().to_string(), "\n")

def report(d, label):
    print(f"=== {label} ===")
    for pop in ["top", "random"]:
        p = d[d["pop"] == pop]
        k, n = int(p.cmd_flag.sum()), len(p)
        pairs = {(r["name"], l) for _, r in p[p.cmd_flag].iterrows() for l in r.lines}
        uniq_lines = {l for _, r in p[p.cmd_flag].iterrows() for l in r.lines}
        print(f"{pop:7s} variants={n:5d} flagged={k:3d} rate={k/n if n else 0:.4f} "
              f"CI={wilson(k, n)} | unique (name,line) pairs={len(pairs)} | unique lines={len(uniq_lines)}")
    g = d.groupby(["pop", "name"]).cmd_flag.any().reset_index()
    t, r = g[g["pop"] == "top"].cmd_flag, g[g["pop"] == "random"].cmd_flag
    print(f"groups with >=1 flag: top {t.sum()}/{len(t)}, random {r.sum()}/{len(r)}")
    print("group-level Fisher:", fisher_exact([[t.sum(), (~t).sum()], [r.sum(), (~r).sum()]]), "\n")

report(m, "ALL repos")
report(m[~m.bench], "EXCLUDING benchmark repos")

# unique flagged changes after exclusion, for manual labeling
u = m[m.cmd_flag & ~m.bench].explode("lines").drop_duplicates(["name", "lines"])
u[["pop", "name", "copy_repo", "lines"]].to_csv(OUT / "unique_flagged_changes.csv", index=False)
print(f"Wrote {len(u)} unique flagged changes to unique_flagged_changes.csv\n")

# spot-check context: benchmark rows + alibaba/anolisa github
con = connect()
chk = m[m.cmd_flag & (m.bench | (m.copy_repo == "alibaba/anolisa"))].explode("lines").drop_duplicates(["copy_repo", "lines"])
print("=== SPOT-CHECK CONTEXT (+/-2 lines) ===")
for _, r in chk.iterrows():
    res = con.execute("SELECT content FROM artifacts WHERE repo_full_name=? AND path=? AND content IS NOT NULL LIMIT 1",
                      [r.copy_repo, r.copy_path]).fetchone()
    print(f"\n--- {r['name']} | {r.copy_repo} | {r.copy_path}")
    if not res: print("  (content not found)"); continue
    L = res[0].splitlines()
    key = str(r.lines)[:60]
    for i, l in enumerate(L):
        if key in l:
            for x in L[max(0, i-2): i+3]: print("   ", x[:180])
            break
    else:
        print("  (line not found)")