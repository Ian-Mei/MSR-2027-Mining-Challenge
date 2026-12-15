"""Concentration of command flags on full_flags.csv (thr=0.6, benchmark excluded). Static text only."""
import ast
from pathlib import Path
import pandas as pd
OUT = Path(__file__).resolve().parents[2] / "results" / "rq2_modified_copies"
df = pd.read_csv(OUT / "full_flags.csv"); df = df[df["thr"] == 0.6].copy()
df = df[~df["copy_repo"].str.contains("malskill", case=False)]
df["cmd_flag"] = df["cmd_flag"].astype(bool)
for c in ["download", "install", "shell"]:
    df[c] = df[c].apply(lambda s: ast.literal_eval(s) if isinstance(s, str) else [])
pd.set_option("display.width", 220)
for pop in ["top", "random"]:
    d = df[df["pop"] == pop]
    g = (d.groupby("name")["cmd_flag"].agg(nvar="size", nflag="sum")
         .sort_values("nflag", ascending=False))
    print(f"\n=== {pop}: {int(g['nflag'].sum())} flags in {len(g)} groups; "
          f"groups with a flag: {int((g['nflag'] > 0).sum())} ===")
    print("flag types: download", int((d["download"].str.len() > 0).sum()),
          "| install", int((d["install"].str.len() > 0).sum()),
          "| shell", int((d["shell"].str.len() > 0).sum()))
    print(g.head(10).assign(rate=lambda x: (x["nflag"] / x["nvar"]).round(3)).to_string())
    for k in (1, 3, 5):
        rest = g.iloc[k:]
        print(f"excluding top {k} flag-groups: rate={rest['nflag'].sum() / rest['nvar'].sum():.4f}")
    for nm in g.index[:3]:
        for _, r in d[(d["name"] == nm) & d["cmd_flag"]].head(2).iterrows():
            ln = (r["download"] + r["install"] + r["shell"])[:1]
            print(f"  [{nm}] {r['copy_repo']}: {ln[0][:130] if ln else ''}")