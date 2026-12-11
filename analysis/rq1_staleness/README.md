# RQ1: Staleness

**Owners:** Ian, Ethan

**Question:** How often do skills become outdated relative to the projects and tools they describe?
Planned experiment: [project plan](../../docs/project_plan.md#experiments).

## Split

- **Ian: repo staleness.** Gap between a skill's last commit (`artifacts.last_commit_at`) and its repo's last push
  (`repos.pushed_at`). Note for threats to validity: `pushed_at` changes on a push to any branch, so it can
  overstate activity on the default branch.
- **Ethan: tool staleness.** Extract tool and version mentions from skill text, then get release dates for those tools.
  This needs data from outside the dataset (GitHub releases, PyPI, npm), so start with a short list of popular tools.

## Done when

TODO: define the criteria for calling RQ1 done. This answers the TA's mid-point question, "How will you know
when you are done?".

## Tasks

- [x] Filter to `history_fetched = 1`; record how many skills are skipped (printed by `run.py`; repo count not yet)
- [x] Repo staleness: gap between the skill's last edit and the repo's last push
- [x] Define "outdated" with explicit thresholds (3, 6 and 12 months) and report each, by location class
- [x] Age-conditioned stale rate (only skills old enough to reach each threshold), to handle right-censoring
- [ ] Tool mentions: extraction rules and a hand-checked sample for precision
- [ ] Tool staleness: skills that mention a version older than the latest major release at snapshot time
- [ ] Top-copied skills vs. random sample, reported separately
- [ ] Statistical test for the top-copied vs. random comparison
- [ ] `FINDINGS.md`: answer, numbers, charts, threats to validity

## Files

- `run.py`: repo staleness analysis. Run from the repo root: `python analysis/rq1_staleness/run.py`.
  Needs the `artifacts` and `repos` tables downloaded.

## Outputs (in `results/rq1_staleness/`)

Which report table or figure each file becomes is in the [root README](../../README.md#reproducing-the-results).

| File | Contents |
| --- | --- |
| `repo_staleness_summary.csv` | n, repos, median and p75 gap, stale share at 3/6/12 months, per location class and overall |
| `repo_staleness_age_conditioned.csv` | eligible skills and stale share per threshold |
| `repo_gap.csv` | per-skill gap in days (raw data) |
| `repo_gap_hist.png` | histogram of the gap in months, log y-axis, threshold lines |
