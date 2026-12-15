"""Group-level bootstrap CIs for the command-flag rate (thr=0.6). Uses saved full_flags.csv."""
from pathlib import Path
import numpy as np, pandas as pd
OUT = Path(__file__).resolve().parents[2] / "results" / "rq2_modified_copies"
B = 10000
rng = np.random.default_rng(0)
df = pd.read_csv(OUT / "full_flags.csv"); df = df[df.thr == 0.6].copy()
df["cmd_flag"] = df["cmd_flag"].astype(bool)

def boot(g, label):
    k, n = g["k"].to_numpy(), g["n"].to_numpy()
    idx = rng.integers(0, len(g), (B, len(g)))
    r = k[idx].sum(1) / n[idx].sum(1)
    print(f"{label:28s} groups={len(g):3d} rate={k.sum()/n.sum():.4f} "
          f"95% group-bootstrap CI=({np.percentile(r, 2.5):.4f}, {np.percentile(r, 97.5):.4f})")
    return k, n

for tag, d in [("all repos", df),
               ("excl. MalSkillBench", df[~df["copy_repo"].str.contains("malskill", case=False)])]:
    print(f"== {tag} ==")
    gs = {}
    for pop in ["top", "random"]:
        g = (d[d["pop"] == pop].groupby("name")["cmd_flag"]
             .agg(k="sum", n="size").reset_index())
        gs[pop] = boot(g, pop)
    (kt, nt), (kr, nr) = gs["top"], gs["random"]
    it = rng.integers(0, len(kt), (B, len(kt))); ir = rng.integers(0, len(kr), (B, len(kr)))
    diff = kt[it].sum(1) / nt[it].sum(1) - kr[ir].sum(1) / nr[ir].sum(1)
    print(f"{'top - random':28s} diff={kt.sum()/nt.sum()-kr.sum()/nr.sum():+.4f} "
          f"95% CI=({np.percentile(diff, 2.5):+.4f}, {np.percentile(diff, 97.5):+.4f})\n")