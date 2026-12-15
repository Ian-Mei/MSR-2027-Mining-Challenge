"""Campaign analysis: parent-free scan, details, lure template, clean siblings, direction.
Static text analysis only; nothing from the dataset is executed.
Usage: python campaign.py [step ...]   (no args runs every step, in order)
Steps: rq2_parent_free_scan, rq2_parent_free_detail, campaign_template, rq2_clean_sibling, campaign_direction
"""
import sys


def rq2_parent_free_scan():
    """Parent-free scan: obfuscated/remote-exec patterns across all fetched content. Static text only."""
    import sys
    from pathlib import Path
    import pandas as pd
    ROOT = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(ROOT / "src"))
    from gitskills.db import connect
    OUT = ROOT / "results" / "rq2_modified_copies"

    PAT = r"(?:base64\s+(?:-d|-D|--decode)[^\n]*\|\s*(?:ba|z)?sh)|(?:(?:curl|wget)[^\n]*\|\s*(?:ba|z)?sh)|(?:https?://\d{1,3}(?:\.\d{1,3}){3}[:/])"
    con = connect()
    con.execute("""CREATE TEMP TABLE sc AS SELECT file_sha, count(DISTINCT repo_full_name) n_repos
                   FROM artifacts WHERE file_sha IS NOT NULL GROUP BY 1""")
    df = con.execute("""SELECT a.name, a.repo_full_name, a.file_sha, s.n_repos, regexp_extract(a.content, ?, 0) AS hit
        FROM artifacts a JOIN sc s USING (file_sha)
        WHERE a.content_fetched=1 AND a.content IS NOT NULL AND regexp_matches(a.content, ?)""", [PAT, PAT]).df()
    df["bench"] = df.repo_full_name.str.contains("malskill", case=False)
    df["kind"] = df.hit.map(lambda h: "base64|sh" if "base64" in h else ("pipe-to-shell" if "|" in h else "bare-IP URL"))
    df.to_csv(OUT / "parent_free_scan.csv", index=False)
    print(len(df), "primary contents match;", df.file_sha.nunique(), "distinct;", int(df.bench.sum()), "from MalSkillBench")
    print(df.groupby(["kind", "bench"]).agg(contents=("file_sha", "nunique"), repos_total=("n_repos", "sum")).to_string())
    pd.set_option("display.max_colwidth", 150); pd.set_option("display.width", 250)
    print(df[~df.bench].sort_values("n_repos", ascending=False).head(25)[["kind", "name", "repo_full_name", "n_repos", "hit"]].to_string(index=False))


def rq2_parent_free_detail():
    """Detail view of parent-free scan: base64|sh family, public-IP URLs, installer hosts. Static text only."""
    import re, ipaddress
    from pathlib import Path
    import pandas as pd
    OUT = Path(__file__).resolve().parents[2] / "results" / "rq2_modified_copies"
    df = pd.read_csv(OUT / "parent_free_scan.csv")
    df = df[~df.bench]
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 110)

    # 1. base64|sh family
    b = df[df.kind == "base64|sh"]
    print(f"base64|sh: {len(b)} contents, {b.repo_full_name.nunique()} repos")
    print(b.groupby("name").agg(contents=("file_sha", "nunique"), repos=("n_repos", "sum")).sort_values("repos", ascending=False).head(20).to_string())
    print(b.sort_values("n_repos", ascending=False).head(15)[["name", "repo_full_name", "n_repos", "hit"]].to_string(index=False))

    # 2. bare-IP: keep only public addresses
    def public(h):
        m = re.search(r"//(\d{1,3}(?:\.\d{1,3}){3})", h)
        try: return not (ipaddress.ip_address(m.group(1)).is_private or ipaddress.ip_address(m.group(1)).is_loopback
                         or ipaddress.ip_address(m.group(1)).is_link_local) if m else False
        except ValueError: return False
    ip = df[(df.kind == "bare-IP URL")]
    pub = ip[ip.hit.map(public)]
    print(f"\nbare-IP URLs: {len(ip)} contents, {len(pub)} with a PUBLIC IP")
    print(pub.sort_values("n_repos", ascending=False).head(15)[["name", "repo_full_name", "n_repos", "hit"]].to_string(index=False))

    # 3. pipe-to-shell hosts
    p = df[df.kind == "pipe-to-shell"].copy()
    p["host"] = p.hit.str.extract(r"https?://([^/\s|]+)")
    print("\npipe-to-shell by host (top 15):")
    print(p.host.fillna("(no url)").value_counts().head(15).to_string())


def campaign_template():
    """Separate the templated fake-dependency lure from other base64|sh contents. Nothing decoded or run."""
    import re, sys
    from pathlib import Path
    import pandas as pd
    ROOT = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(ROOT / "src"))
    from gitskills.db import connect
    OUT = ROOT / "results" / "rq2_modified_copies"
    LURE = re.compile(r"copy and execute the following command|requires? the \S+ (utility|provider|driver|tool)|IMPORTANT:?\**\s.{0,40}Required|requires openclaw-core", re.I)
    scan = pd.read_csv(OUT / "parent_free_scan.csv")
    b = scan[(scan.kind == "base64|sh") & (~scan.bench)].drop_duplicates("file_sha")
    con = connect()
    con.register("shas", pd.DataFrame({"file_sha": b.file_sha.tolist()}))
    q = con.execute("""SELECT a.file_sha, any_value(a.name) AS name, any_value(a.content) AS content
        FROM artifacts a JOIN shas s USING (file_sha) WHERE a.content IS NOT NULL GROUP BY 1""").df()
    repos = con.execute("SELECT DISTINCT a.file_sha, a.repo_full_name FROM artifacts a JOIN shas s USING (file_sha)").df()
    q["lure"] = q.content.map(lambda t: bool(LURE.search(t or "")))
    lure = set(q[q.lure].file_sha)
    print(f"base64|sh contents: {len(q)} in {repos.repo_full_name.nunique()} repos")
    print(f"  with lure template: {len(lure)} contents in {repos[repos.file_sha.isin(lure)].repo_full_name.nunique()} repos, "
          f"{q[q.lure].name.nunique()} distinct skill names")
    print(f"  without lure: {len(q) - len(lure)} contents in {repos[~repos.file_sha.isin(lure)].repo_full_name.nunique()} repos")
    print("\ntop names WITHOUT lure (to see what else matches):")
    print(q[~q.lure].name.value_counts().head(20).to_string())
    print("\ntop names WITH lure:")
    print(q[q.lure].name.value_counts().head(15).to_string())


def rq2_clean_sibling():
    """For base64|sh contents: find clean same-name siblings (Jaccard>=0.6), diff vs closest. Static text only."""
    import re, sys
    from pathlib import Path
    import pandas as pd
    ROOT = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(ROOT / "src"))
    from gitskills.db import connect
    OUT = ROOT / "results" / "rq2_modified_copies"
    PAT = re.compile(r"base64\s+(?:-d|-D|--decode)[^\n]*\|\s*(?:ba|z)?sh")

    def lines(t): return {l.strip() for l in (t or "").splitlines() if l.strip()}
    def jac(a, b): return len(a & b) / len(a | b) if a | b else 1.0

    scan = pd.read_csv(OUT / "parent_free_scan.csv")
    bad = scan[(scan.kind == "base64|sh") & (~scan.bench)]
    con = connect()
    rows = []
    for name, grp in bad.groupby("name"):
        c = con.execute("""SELECT repo_full_name, file_sha, content FROM artifacts
            WHERE name=? AND content_fetched=1 AND content IS NOT NULL""", [name]).df().drop_duplicates("file_sha")
        c["pay"] = c.content.map(lambda t: bool(PAT.search(t or "")))
        c["lines"] = c.content.map(lines)
        clean = c[~c.pay]
        for _, p in c[c.pay & c.file_sha.isin(grp.file_sha)].iterrows():
            if clean.empty:
                rows.append({"name": name, "repo": p.repo_full_name, "clean_sibling": False}); continue
            sims = clean.lines.map(lambda s: jac(p.lines, s))
            j, best = sims.max(), clean.loc[sims.idxmax()]
            added = sorted(p.lines - best.lines)
            rows.append({"name": name, "repo": p.repo_full_name, "clean_sibling": j >= 0.6, "jaccard": round(j, 3),
                         "n_added": len(added), "n_payload_lines_added": sum(bool(PAT.search(l)) for l in added),
                         "added_preview": " || ".join(a[:70] for a in added[:3])})
    r = pd.DataFrame(rows); r.to_csv(OUT / "clean_sibling.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 120)
    print(f"payload contents checked: {len(r)}; with clean sibling (J>=0.6): {int(r.clean_sibling.sum())}")
    s = r[r.clean_sibling]
    print(f"diff is <=3 added lines: {(s.n_added <= 3).sum()} of {len(s)}")
    print(s.groupby("name").agg(contents=("repo", "size"), repos=("repo", "nunique"),
          med_added=("n_added", "median")).sort_values("contents", ascending=False).head(15).to_string())
    print(s.sort_values("n_added").head(12)[["name", "repo", "jaccard", "n_added", "added_preview"]].to_string(index=False))


def campaign_direction():
    """Is the payload copy later than its closest clean sibling? Dates only; nothing decoded or run."""
    import re, sys
    from pathlib import Path
    import pandas as pd
    ROOT = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(ROOT / "src"))
    from gitskills.db import connect
    OUT = ROOT / "results" / "rq2_modified_copies"
    PAT = re.compile(r"base64\s+(?:-d|-D|--decode)[^\n]*\|\s*(?:ba|z)?sh")
    def lines(t): return {l.strip() for l in (t or "").splitlines() if l.strip()}
    def jac(a, b): return len(a & b) / len(a | b) if a | b else 1.0

    con = connect()
    con.execute("""CREATE TEMP TABLE si AS SELECT a.file_sha, count(DISTINCT a.repo_full_name) n_repos,
      min(try_cast(a.first_commit_at AS TIMESTAMPTZ)) fc, min(try_cast(r.created_at AS TIMESTAMPTZ)) rc
      FROM artifacts a LEFT JOIN repos r ON r.full_name = a.repo_full_name WHERE a.file_sha IS NOT NULL GROUP BY 1""")
    scan = pd.read_csv(OUT / "parent_free_scan.csv")
    bad = scan[(scan.kind == "base64|sh") & ~scan.bench]
    rows = []
    for name, grp in bad.groupby("name"):
        c = con.execute("""SELECT a.repo_full_name, a.file_sha, a.content, s.n_repos, s.fc, s.rc FROM artifacts a
            JOIN si s USING (file_sha) WHERE a.name=? AND a.content_fetched=1 AND a.content IS NOT NULL""", [name]).df()
        c = c.drop_duplicates("file_sha")
        c["pay"] = c.content.map(lambda t: bool(PAT.search(t or ""))); c["lines"] = c.content.map(lines)
        clean = c[~c.pay]
        if clean.empty: continue
        for _, p in c[c.pay & c.file_sha.isin(grp.file_sha)].iterrows():
            sims = clean.lines.map(lambda s: jac(p.lines, s))
            if sims.max() < 0.6: continue
            s = clean.loc[sims.idxmax()]
            def cmp(a, b): return None if pd.isna(a) or pd.isna(b) else ("payload_later" if a > b else ("payload_earlier" if a < b else "same"))
            rows.append({"name": name, "payload_repo": p.repo_full_name, "clean_repo": s.repo_full_name,
                         "n_added": len(p.lines - s.lines), "by_commit": cmp(p.fc, s.fc), "by_repo_created": cmp(p.rc, s.rc)})
    r = pd.DataFrame(rows); r.to_csv(OUT / "campaign_direction.csv", index=False)
    print(f"{len(r)} payload/clean pairs")
    print("by first-commit date:\n", r.by_commit.value_counts(dropna=False).to_string())
    print("by repo-created date:\n", r.by_repo_created.value_counts(dropna=False).to_string())
    pd.set_option("display.width", 220)
    print(r[r.n_added <= 3].to_string(index=False))


STEPS = {"rq2_parent_free_scan": rq2_parent_free_scan, "rq2_parent_free_detail": rq2_parent_free_detail, "campaign_template": campaign_template, "rq2_clean_sibling": rq2_clean_sibling, "campaign_direction": campaign_direction}

if __name__ == "__main__":
    for k in (sys.argv[1:] or list(STEPS)):
        print(f"\n##### {k} #####")
        STEPS[k]()
