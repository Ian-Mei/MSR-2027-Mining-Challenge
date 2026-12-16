# RQ1: Staleness

**Question:** How often do skills become outdated relative to the projects and tools they describe?

## Method

- **Repo staleness.** Gap between a skill's last commit (`artifacts.last_commit_at`) and its repo's last push
  (`repos.pushed_at`). Caveat: `pushed_at` changes on a push to any branch, so it can
  overstate activity on the default branch.
- **Tool staleness.** Extract versioned tool mentions from skill text (e.g. "Python 3.8", `node@16`,
  `django==3.2`) for the tools covered by [endoflife.date](https://endoflife.date), which gives release and
  end-of-life (EOL) dates per release cycle. Responses are cached to a committed JSON file so results repeat.
  Mentions with no version are excluded.
  - **Primary measure: EOL at snapshot.** A mention is stale if its release cycle was past EOL on the snapshot
    date (2026-07-09); a skill is stale if it has at least one stale mention. This avoids the problem that some
    tools rarely bump the major version (Python has been 3.x since 2008), and "tells agents to use an
    unsupported version" is a clear harm.
  - **Mention vs. instruction.** A mention isn't always an instruction: in a labelled sample, about half the
    stale exact mentions were examples, feature notes, migration history or warnings. So stale is reported three
    ways: (1) _any mention_: any stale exact mention (upper bound); (2) _newest version_: a stale mention counts
    only if the skill names no newer version of the same tool, since an older version next to a newer one is
    mostly the "from" side of a migration, a "not supported" warning or a comparison; (3) _instructs_: an
    estimate from a hand-labelled stratified sample of stale skills (60 still stale under (2), 40 stale only under
    (1)), with a 95% CI.
  - **Born stale vs. went stale.** Born stale: the version was already EOL at the skill's last commit
    (`last_commit_at`). Went stale: it reached EOL after the last commit and the skill was not updated. Only the
    second is a maintenance failure, so the two are reported separately.
  - **Secondary measure: technical lag in days.** Days between the release of the mentioned version and the newest
    release of that tool at the snapshot (technical lag, Gonzalez-Barahona et al. 2017; libyears, Cox et al. 2015).
    A continuous measure, compared with a Mann-Whitney U test.
  - **Majors behind** (mentioned major older than the latest major released by the snapshot) is reported as a
    sensitivity check.
- **Outdated copies.** Exact copies of skills from four popular source repos, compared with the source's current
  version of the same skill (`copy_lag.py`).
- **Retired AI models.** Skills that name an AI model ID that was shut down by the snapshot (`model_staleness.py`).

## Files

- `run.py`: repo staleness analysis. Run from the repo root: `python analysis/rq1_staleness/run.py`.
  Needs the `artifacts` and `repos` tables downloaded.
- `tool_staleness.py`: tool staleness analysis (about 1 minute). Run from the repo root:
  `python analysis/rq1_staleness/tool_staleness.py`. Needs the `artifacts` table. Reads EOL data from
  `eol_cache.json`; `--refresh-eol` re-fetches it from endoflife.date (results may then change).
  - Population: `history_fetched = 1 AND dedup_primary` (458,137 skills; `run.py` skips `dedup_primary`, 411 more rows).
  - A mention is a _minimum_ (really "not one exact version") if written with `+`, `>=`, "requires", "since",
    "at least", "or later", "and earlier", "is the floor", 以上, or a range ("3.8-3.11", "3.10–3.12");
    otherwise _exact_. Exact is the primary result.
  - Matches that are not the tool are dropped: package names (`pytest-django`, `@types/node`, `protoc-gen-go`),
    TypeScript's `"module": "Node16"`, speed ratios ("10-20x faster than Node.js"), and shell redirects after a
    file name (`App.vue 2>&1`, `*.vue 2>/dev/null`).
  - Known small error, kept on purpose: CLI flags such as `--node10TypeCompat` (1 skill) are extracted as Node 10.
    One-word names can't be rejected safely, because `target: 'node18'` and `using: 'node24'` are real versions.
  - Bare majors ("Rails 8", "Vue 3") map to the newest cycle in that major, so their lag is understated. Versions
    with a dot that endoflife.date doesn't list (e.g. "Go 1.36") are dropped, not mapped.
  - A match means the skill _mentions_ the version, not that it tells the agent to use it: examples, feature
    notes ("(.NET 8+)"), migration history and warnings also count. The newest-version rule and the
    instruction sample (above) handle this.
  - Newest-version rule: "newer" = smaller lag, over exact and minimum mentions of the tool in the same skill. Its
    known failure mode is multi-version support ("must stay importable under Python 3.9", "Laravel 11 or 12",
    install steps for Ubuntu 20.04 and 22.04), where the older version is a real target.
  - A cycle with no EOL date that endoflife.date marks `isEol: false` (Vue 3.5, Tailwind 4, Go 1.26) is supported:
    judged and not stale. React is the only tool with no EOL data at all, so React mentions count for lag and majors
    behind only.
  - Majors behind is weak for Python, Go and Kubernetes (always 0) and Ubuntu (counts yearly releases).
  - `last_commit_at` after the snapshot is real (the crawl ran until 2026-07-20); those stale skills are born stale.
  - `--all-skills` (robustness check, about 4 minutes): runs only the stale rate on every distinct skill
    (`dedup_primary`, history or not) and writes `tool_staleness_all_skills.csv`; nothing else is written. Born vs.
    went is skipped (skills without history have no `last_commit_at`). The 458K skills are a subset of the 1.88M,
    so the chi-square test compares the two disjoint groups, with history vs. without history; the "with history"
    rows equal the main run.
- `eol_cache.json`: endoflife.date data (API v1) for the 43 products, with fetch date and schema version; the 25 products added later carry their fetch date under `added` (committed).
- `precision_labels.csv`: hand-labelled copy of `precision_sample.csv` (committed).
- `instruction_labels.csv`: hand-labelled copy of `instruction_sample.csv` (committed). `instructs` = 1
  if the skill tells the agent to use, target, stay compatible with, or work in a project on that EOL version,
  including copyable code or config (`FROM node:18`, `runtime: nodejs18.x`) even under an "Example" heading. 0 for a
  placeholder or "e.g.", sample output, a feature note ("(Go 1.22+)"), history or a migration "from", a warning or
  "not supported", or an audit or lookup of old versions.
- `copy_lag.py`: outdated copies of skills from four popular source repos (under 1 minute). Run from the repo root:
  `python analysis/rq1_staleness/copy_lag.py`. Needs the `artifacts` and `repos` tables. Reads the source versions from
  `upstream_versions.csv`; `--refresh-upstreams` rebuilds that file from git clones in `data/upstreams/` (needs git and
  network access). Delete `data/upstreams/` first to pick up new commits.
- `upstream_versions.csv`: every `SKILL.md` version in the four source repos, with when it appeared and when it was
  replaced (committed).
- `model_staleness.py`: skills that name retired AI models (under 1 minute). Run from the repo root:
  `python analysis/rq1_staleness/model_staleness.py`. Needs the `artifacts` table.
- `model_retirements.csv`: 89 model IDs shut down by the snapshot, with date and source page (committed).
- `model_labels.csv`: labelled copy of `model_sample.csv` (committed). `instructs` = 1 if the skill uses, recommends or
  offers the retired model; 0 for a placeholder, a naming example, a warning or history.

## Outputs (in `results/rq1_staleness/`)

Which report table or figure each file becomes is in the [root README](../../README.md#reproducing-the-results).

| File                                 | Contents                                                                                                                                                                                                                                  |
| ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `repo_staleness_summary.csv`         | n, repos, median and p75 gap, stale share at 3/6/12 months, per location class and overall                                                                                                                                                |
| `repo_staleness_age_conditioned.csv` | eligible skills and stale share per threshold                                                                                                                                                                                             |
| `repo_gap.csv`                       | per-skill gap in days (raw data)                                                                                                                                                                                                          |
| `repo_gap_hist.png`                  | histogram of the gap in months, log y-axis, threshold lines                                                                                                                                                                               |
| `tool_mentions.csv`                  | one row per (skill, tool, version, kind): matched text, cycle, EOL date, stale, born/went, lag, majors behind, `superseded`, `stale_newest`, `timing_newest`. Read `version` as text                                                      |
| `tool_staleness_summary.csv`         | skills, judgeable, stale, born, went, median lag; per measure (any mention, newest version), exact and all mentions, per tool and overall                                                                                                 |
| `tool_copied_vs_rest.csv`            | copied (10+) vs. rest, per measure: sizes, stale share, median lag, Fisher's exact and Mann-Whitney U                                                                                                                                     |
| `tool_majors_behind.csv`             | mentions by number of majors behind (exact mentions)                                                                                                                                                                                      |
| `precision_sample.csv`               | 200 random mentions with context and an empty `correct` column, to hand-label                                                                                                                                                             |
| `tool_precision.csv`                 | precision overall and by kind (only once `precision_labels.csv` exists)                                                                                                                                                                   |
| `instruction_sample.csv`             | 100 stale skills (stratum A: 60 still stale under the newest-version rule; B: 40 stale only through superseded mentions) with up to 2 mentions, heading and context, and an empty `instructs` column, to hand-label                       |
| `tool_instruction_estimate.csv`      | per stratum: labelled share that instructs (Wilson 95% CI); total: estimated skills instructing an EOL version and share of judgeable skills, 95% CI (stratified, finite-population corrected). Only once `instruction_labels.csv` exists |
| `tool_staleness_all_skills.csv`      | robustness (`--all-skills` only): per measure and exact / all mentions, for all distinct skills, with history and without history: population, judgeable, stale, stale share; chi-square (with vs. without history)                       |
| `tool_lag_hist.png`                  | lag in years for exact mentions, stacked by past EOL / supported / no EOL data                                                                                                                                                            |
| `copy_lag_summary.csv`               | per source repo and overall: pairs, removed, judged, outdated share, median versions and days behind                                                                                                                                      |
| `copy_lag_pairs.csv`                 | one row per (repo, skill) copy: version status, versions and days behind (raw data)                                                                                                                                                       |
| `copy_lag_by_skill.csv`              | the same summary per source skill                                                                                                                                                                                                         |
| `copy_lag_by_repo_activity.csv`      | outdated copies in repos still pushed to, or created, after the version was replaced                                                                                                                                                      |
| `copy_lag_sensitivity.csv`           | outdated share with a 30 / 90 day minimum, and with each repo counted once                                                                                                                                                                |
| `model_mentions.csv`                 | one row per (skill, model ID): retirement date and context (raw data)                                                                                                                                                                     |
| `model_staleness_summary.csv`        | skills naming a model, a retired model, only retired models; already retired vs. went stale                                                                                                                                               |
| `model_by_id.csv`                    | skills per retired model ID                                                                                                                                                                                                               |
| `model_went_stale_exposure.csv`      | how long before the snapshot the went-stale models were shut down                                                                                                                                                                         |
| `model_copied_vs_rest.csv`           | copied (10+) vs. rest: share naming a retired model, Fisher's exact                                                                                                                                                                       |
| `model_sample.csv`                   | 60 random skills naming a retired model, with context, to label                                                                                                                                                                           |
| `model_instruction_estimate.csv`     | labelled share that really uses the retired model, Wilson 95% CI                                                                                                                                                                          |
