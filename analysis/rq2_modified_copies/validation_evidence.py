"""Evidence printing for the manual labels.
Static text analysis only; nothing from the dataset is executed.
Usage: python validation_evidence.py [step ...]   (no args runs every step, in order)
Steps: validate_full, url_evidence, spotcheck
"""
import sys


def validate_full():
    """Concentration check + evidence for RQ2 command flags (thr=0.6). Static text only."""
    import ast
    from pathlib import Path
    import pandas as pd
    from scipy.stats import fisher_exact

    OUT = Path(__file__).resolve().parents[2] / "results" / "rq2_modified_copies"
    df = pd.read_csv(OUT / "full_flags.csv")
    for c in ["download", "install", "shell"]:
        df[c] = df[c].apply(lambda s: ast.literal_eval(s) if isinstance(s, str) else [])
    m = df[df.thr == 0.6]
    f = m[m.cmd_flag]

    print("Flags per skill name:\n", f.groupby(["pop", "name"]).size().sort_values(ascending=False).head(15))
    print("\nFlags per copy repo:\n", f.groupby("copy_repo").size().sort_values(ascending=False).head(10))

    g = m.groupby(["pop", "name"]).cmd_flag.any().reset_index()
    t = g[g["pop"] == "top"].cmd_flag; r = g[g["pop"] == "random"].cmd_flag
    print(f"\nGroups with >=1 command flag: top {t.sum()}/{len(t)}, random {r.sum()}/{len(r)}")
    print("Fisher at group level:", fisher_exact([[t.sum(), (~t).sum()], [r.sum(), (~r).sum()]]))

    print("\n--- evidence ---")
    for i, (_, x) in enumerate(f.iterrows(), 1):
        ev = (x.download + x.install + x.shell)[:2]
        print(f"[{i}] {x['pop']} | {x['name']} | {x.copy_repo}")
        for l in ev: print("    +", l[:160])


def url_evidence():
    """Evidence for URL flags (thr=0.6), deduped. Static text only; nothing is fetched."""
    import ast, sys
    from pathlib import Path
    import pandas as pd
    ROOT = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(ROOT / "src"))
    from gitskills.db import connect
    OUT = ROOT / "results" / "rq2_modified_copies"
    df = pd.read_csv(OUT / "full_flags.csv")
    df = df[(df.thr == 0.6) & df.url_flag & ~df.copy_repo.str.contains("malskill", case=False)].copy()
    df["urls"] = df.new_urls.apply(ast.literal_eval)
    df["key"] = df.apply(lambda r: (r["name"], tuple(r.urls)), axis=1)
    u = df.drop_duplicates("key")
    print(f"{len(df)} URL-flagged variants -> {len(u)} unique (name, urls) pairs")
    s = u.sample(min(30, len(u)), random_state=0)
    con = connect()
    for i, (_, r) in enumerate(s.iterrows(), 1):
        res = con.execute("SELECT content FROM artifacts WHERE repo_full_name=? AND path=? AND content IS NOT NULL LIMIT 1",
                          [r.copy_repo, r.copy_path]).fetchone()
        line = next((l.strip() for l in (res[0].splitlines() if res else []) if r.urls[0] in l), "(line not found)")
        print(f"[{i}] {r['pop']} | {r['name']} | {r.copy_repo}\n    {r.urls[:2]}\n    + {line[:170]}")
    


def spotcheck():
    """Print context for four spot-check items. Static text only."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
    from gitskills.db import connect
    con = connect()
    items = [("find-skills", "josevelaz/dotfiles", "hostname"),
             ("security-audit", "Trompetilla/Skills", "Copy and execute"),
             ("twitter", "Sompote/Tiger_bot", "openclaw-core")]
    for name, repo, key in items:
        r = con.execute("SELECT content FROM artifacts WHERE name=? AND repo_full_name=? AND content IS NOT NULL LIMIT 1", [name, repo]).fetchone()
        print(f"\n=== {name} | {repo}")
        if not r: print("  (not found)"); continue
        L = r[0].splitlines()
        for i, l in enumerate(L):
            if key in l:
                for x in L[max(0, i-3): i+4]: print("   ", x[:160])
                break


STEPS = {"validate_full": validate_full, "url_evidence": url_evidence, "spotcheck": spotcheck}

if __name__ == "__main__":
    for k in (sys.argv[1:] or list(STEPS)):
        print(f"\n##### {k} #####")
        STEPS[k]()
