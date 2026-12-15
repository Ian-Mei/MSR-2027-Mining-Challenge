"""RQ1 (staleness), copy side: are copies of popular skills older than the source's current version?

`artifacts.file_sha` is the git blob SHA of a SKILL.md, so a copy can be matched byte for byte to one version in
the source repo's git history. For four popular source repos we list every SKILL.md version on the default branch
(first-parent history) and look each one up in GitSkills.

- unit:     one (repo, skill) pair. Several copies of a skill in one repo count once; the pair is current if any of
            them is current.
- outdated: the copied version was no longer anywhere in the source at the snapshot (2026-07-09), and the source
            still had a skill of that name, so a newer version existed.
- removed:  the source no longer had a skill of that name. Reported, but left out of the outdated share.
- Edited copies match no version, so they are not counted at all (they belong to RQ2).

The version list is cached in upstream_versions.csv (committed). --refresh-upstreams rebuilds it from blobless
clones in data/upstreams/ (git-ignored; needs git and network access).

Run from the repo root:  python analysis/rq1_staleness/copy_lag.py [--refresh-upstreams]
Writes results/rq1_staleness/copy_lag_{pairs,summary,by_skill,by_repo_activity,sensitivity}.csv.
"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from gitskills.db import connect  # noqa: E402
from gitskills.paths import results_dir  # noqa: E402

OUT = results_dir("rq1_staleness")
VERSIONS = Path(__file__).resolve().parent / "upstream_versions.csv"
CLONES = ROOT / "data" / "upstreams"
UPSTREAMS = ["anthropics/skills", "obra/superpowers", "vercel-labs/agent-skills",
             "nextlevelbuilder/ui-ux-pro-max-skill"]
SNAPSHOT_END = pd.Timestamp("2026-07-10", tz="UTC")  # versions current at the end of 2026-07-09
CRAWL_END = pd.Timestamp("2026-07-21", tz="UTC")  # the crawl ran until 2026-07-20, so copies can be this new
MAINTAINED_DAYS = 30


def git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True, encoding="utf-8").stdout


def versions_of(upstream: str) -> list[dict]:
    """One row per (skill, blob) ever on the default branch: when it was first present and when it disappeared."""
    clone = CLONES / upstream.replace("/", "__")
    if not clone.exists():
        clone.parent.mkdir(parents=True, exist_ok=True)
        git("clone", "-q", "--bare", "--filter=blob:none", f"https://github.com/{upstream}.git", str(clone))
    repo = ("-C", str(clone))
    commits = [line.split(" ") for line in
               git(*repo, "log", "--first-parent", "--reverse", "--format=%H %cI", "HEAD").splitlines()]
    commits = [(sha, pd.Timestamp(when).tz_convert("UTC")) for sha, when in commits]
    commits = [c for c in commits if c[1] < CRAWL_END]

    seen: dict[tuple[str, str], dict] = {}
    at_snapshot: set[str] = set()
    for i, (sha, when) in enumerate(commits):
        present = set()
        for entry in git(*repo, "ls-tree", "-r", "-z", sha).split("\0"):
            if not entry:
                continue
            meta, path = entry.split("\t", 1)
            parts = path.split("/")
            if parts[-1].lower() == "skill.md":
                present.add((parts[-2] if len(parts) > 1 else upstream.split("/")[1], meta.split(" ")[2]))
        for key in present:
            row = seen.setdefault(key, {"upstream": upstream, "skill": key[0], "blob": key[1], "first_seen": when})
            row["last_index"] = i
        if when < SNAPSHOT_END:
            at_snapshot = {skill for skill, _ in present}
    for row in seen.values():
        gone = row.pop("last_index") + 1
        row["gone_at"] = commits[gone][1] if gone < len(commits) else pd.NaT
        row["skill_at_snapshot"] = row["skill"] in at_snapshot
    print(f"{upstream}: {len(commits)} commits, {len(seen)} skill versions, {len(at_snapshot)} skills at snapshot")
    return list(seen.values())


def load_versions(refresh: bool) -> pd.DataFrame:
    if refresh or not VERSIONS.exists():
        rows = [r for u in UPSTREAMS for r in versions_of(u)]
        pd.DataFrame(rows).sort_values(["upstream", "skill", "first_seen", "blob"]).to_csv(
            VERSIONS, index=False, lineterminator="\n")
    v = pd.read_csv(VERSIONS)
    for col in ("first_seen", "gone_at"):
        v[col] = pd.to_datetime(v[col], utc=True, format="ISO8601")
    return v


def classify(v: pd.DataFrame) -> pd.DataFrame:
    """One row per blob: current, outdated or removed at the snapshot, across all sources."""
    v = v.copy()
    v["current"] = v.gone_at.isna() | (v.gone_at >= SNAPSHOT_END)
    by_skill = {k: g for k, g in v.groupby(["upstream", "skill"])}
    v["versions_behind"] = [
        0 if r.current else int(((by_skill[(r.upstream, r.skill)].first_seen >= r.gone_at)
                                 & (by_skill[(r.upstream, r.skill)].first_seen < SNAPSHOT_END)).sum())
        for r in v.itertuples()]
    # A blob can sit in several sources or skill names: current anywhere wins, then the earliest appearance.
    v = v.sort_values(["current", "skill_at_snapshot", "first_seen"], ascending=[False, False, True])
    v = v.drop_duplicates("blob").copy()
    v["status"] = "outdated"
    v.loc[~v.skill_at_snapshot, "status"] = "removed"
    v.loc[v.current, "status"] = "current"
    v["days_behind"] = (SNAPSHOT_END - v.gone_at).dt.total_seconds() / 86400
    return v


def summarise(d: pd.DataFrame) -> pd.Series:
    judged = d[d.status != "removed"]
    old = judged[judged.status == "outdated"]
    return pd.Series({"pairs": len(d), "repos": d.repo.nunique(), "removed": len(d) - len(judged),
                      "judged": len(judged), "outdated": len(old),
                      "outdated_share": len(old) / len(judged) if len(judged) else float("nan"),
                      "median_versions_behind": old.versions_behind.median(),
                      "median_days_behind": old.days_behind.median()})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--refresh-upstreams", action="store_true", help="rebuild upstream_versions.csv")
    blobs = classify(load_versions(parser.parse_args().refresh_upstreams))

    con = connect()
    con.execute("SET enable_progress_bar=false")
    con.register("blobs", blobs[["blob", "upstream", "skill", "status", "gone_at", "versions_behind", "days_behind"]])
    con.register("sources", pd.DataFrame({"name": [u.lower() for u in UPSTREAMS]}))
    files = con.execute("""
        SELECT a.repo_full_name AS repo, a.path, b.*, r.stars,
               CAST(r.created_at AS TIMESTAMPTZ) AS created_at, CAST(r.pushed_at AS TIMESTAMPTZ) AS pushed_at
        FROM artifacts a JOIN blobs b ON a.file_sha = b.blob
        LEFT JOIN repos r ON r.full_name = a.repo_full_name
        WHERE lower(a.repo_full_name) NOT IN (SELECT name FROM sources)""").df()
    judged_files = files[files.status != "removed"]
    print(f"exact copies (files): {len(files):,}; outdated {(judged_files.status == 'outdated').mean():.1%} "
          f"of {len(judged_files):,} judged files")

    # Best copy per (repo, skill): current first, then removed, then the least outdated.
    files["rank"] = files.status.map({"current": 0, "outdated": 1, "removed": 2})
    pairs = (files.sort_values(["rank", "days_behind", "repo", "path"])
             .drop_duplicates(["repo", "upstream", "skill"]).drop(columns="rank"))
    pairs.to_csv(OUT / "copy_lag_pairs.csv", index=False)

    summary = pd.concat([pairs.groupby("upstream").apply(summarise, include_groups=False),
                         summarise(pairs).to_frame("ALL").T]).rename_axis("upstream")
    summary.to_csv(OUT / "copy_lag_summary.csv")
    print(summary.round(3).to_string())

    skills = pairs.groupby(["upstream", "skill"]).apply(summarise, include_groups=False)
    changed = blobs[blobs.status != "removed"].groupby(["upstream", "skill"]).size().rename("versions")
    skills = skills.join(changed).sort_values("pairs", ascending=False)
    skills.to_csv(OUT / "copy_lag_by_skill.csv")
    print("\nmost copied skills:\n" + skills.head(15).round(3).to_string())

    old = pairs[pairs.status == "outdated"]
    n = len(old)
    # Only versions replaced more than MAINTAINED_DAYS before the snapshot can have a repo pushed that long after.
    settled = old[old.days_behind > MAINTAINED_DAYS]
    maintained = (settled.pushed_at - settled.gone_at).dt.total_seconds() / 86400 > MAINTAINED_DAYS
    activity = pd.DataFrame([
        ("outdated pairs", n, 1.0),
        (f"outdated pairs replaced more than {MAINTAINED_DAYS} days before the snapshot", len(settled), len(settled) / n),
        (f"  of those: repo pushed to more than {MAINTAINED_DAYS} days after the version was replaced",
         int(maintained.sum()), maintained.mean()),
        ("repo created after the version was replaced (copied when already outdated)",
         int((old.created_at > old.gone_at).sum()), (old.created_at > old.gone_at).mean()),
    ], columns=["group", "pairs", "share"])
    activity.to_csv(OUT / "copy_lag_by_repo_activity.csv", index=False)
    print("\n" + activity.round(3).to_string(index=False))

    # Sensitivity: ignore versions replaced only just before the snapshot, and stop big repos dominating.
    judged = pairs[pairs.status != "removed"].assign(old=lambda d: d.status == "outdated")
    per_repo = judged.groupby("repo").old.agg(["any", "mean"])
    sens = pd.DataFrame([
        ("pairs outdated", judged.old.mean()),
        *((f"pairs outdated by more than {t} days", (judged.old & (judged.days_behind > t)).mean()) for t in (30, 90)),
        ("repos with at least one outdated copy", per_repo["any"].mean()),
        ("mean share outdated, each repo counted once", per_repo["mean"].mean()),
    ], columns=["measure", "share"])
    sens.to_csv(OUT / "copy_lag_sensitivity.csv", index=False)
    print(f"\nsensitivity ({len(judged):,} pairs, {len(per_repo):,} repos):\n" + sens.round(3).to_string(index=False))

    top = con.execute("""SELECT a.file_sha, count(*) AS copies, max(b.skill) AS skill, max(b.status) AS status
        FROM artifacts a LEFT JOIN blobs b ON b.blob = a.file_sha GROUP BY 1 ORDER BY 2 DESC LIMIT 5""").df()
    print("\nmost copied SKILL.md files in the dataset:\n" + top.to_string(index=False))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
