# MSR 2027 Mining Challenge: GitSkills

CS 520 (Fall 2026, UMass Amherst) final project, and its **replication package**. We mine the
[GitSkills](https://arxiv.org/abs/2608.10906) dataset of agent-skill files (`SKILL.md`) on GitHub, following
direction 5 (maintenance and trust) of the
[MSR 2027 Mining Challenge](https://2027.msrconf.org/track/msr-2027-mining-challenge).

## Research questions

- **RQ1**: How often do skills become outdated relative to the projects and tools they describe?
- **RQ2**: Do modified copies of widely reused skills introduce command execution or network access absent from the original?
- **RQ3**: How often do skills bundle executable files, and how widely are these skills copied?

## Report

The report source is [paper/main.tex](paper/main.tex) (sections in `paper/sections/`, figures in `paper/figures/`).
Build it with `cd paper && latexmk -pdf main.tex`.

## Dataset

GitSkills (Destefanis, Graziotin, Vaccargiu, Ortu; MSR '27) holds 3,797,117 `SKILL.md` occurrences
from 282,200 public GitHub repositories, collected in July 2026. They dedupe to 1,877,981 distinct contents.

| Source                 | Link                                                   | Notes                                                                                                |
| ---------------------- | ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------- |
| Hugging Face (Parquet) | https://huggingface.co/datasets/mvaccargiu/gitskills   | **What we use**, pinned to revision `ebab17454a7c236f8f26b183567f1a126f42e3f8`. One folder per table |
| Zenodo (full SQLite)   | https://doi.org/10.5281/zenodo.21875637                | ~44 GB single file                                                                                   |
| GitHub sample          | https://github.com/giuseppedestefanis/gitskills-sample | Small zip for quick looks                                                                            |

Tables:

- `artifacts` (3.8M rows): one row per `SKILL.md` occurrence. Columns include repo, path, `location_class`,
  content and hash, parsed front matter (`name`, `description`), `dedup_primary`, commit history
  (first and last commit with author type), and sibling and script flags.
- `artifact_siblings` (7.3M rows): the other files in each skill's folder (scripts, references, and so on).
- `repos` (282K rows): stars, forks, language, license, created and pushed dates.
- `mining_runs` (7 rows): provenance of the collection queries.

## Setup

Tested with Python 3.14 on macOS. Needs about 13 GB of free disk for the full download. RAM and runtime (fresh
clone, macOS):

- tool_staleness.py: about 1.5 min and 3.9 GB peak memory; with --all-skills, about 4 min and 4.4 GB.
- rq2_modified_copies/rq2_full.py: about 16 min and 2.6 GB peak memory.
- rq2_modified_copies/campaign.py: about 19 min and 2.6 GB peak memory.
- rq2_modified_copies/refine_full.py: about 2 min and 2.0 GB peak memory.
- rq2_modified_copies/bootstrap_groups.py: under 1 sec and 0.2 GB peak memory.
- rq2_modified_copies/flag_concentration.py: under 1 sec and 0.2 GB peak memory.
- rq2_modified_copies/check_parts.py: under 1 sec and 0.5 GB peak memory.
- rq3_bundled_scripts/run.py: about 12 min across all 45 artifact_siblings parts.

```bash
python -m venv .venv
source .venv/bin/activate          # macOS/Linux; on Windows Git Bash use .venv/Scripts/activate
pip install -r requirements.txt
```

`requirements.txt` gives minimum versions; `requirements-lock.txt` pins the exact versions of the environment that
produced the reported results (`pip install -r requirements-lock.txt` to match it).

## Obtaining the data

The data is too large for git (the full Parquet mirror is about 12.5 GB). `scripts/download_data.py` fetches the
pinned revision from Hugging Face into `data/gitskills/data/<table>/part-*.parquet`, which git ignores.

```bash
# Everything the analyses need (all parts of all four tables)
python scripts/download_data.py --tables all

# Or, for a quick look: small tables plus 2 parts of artifacts
python scripts/download_data.py --tables repos mining_runs
python scripts/download_data.py --tables artifacts --parts 2
python scripts/explore.py
```

Reported results use the **full** download; results from a partial download will differ.

Query the data with DuckDB:

```python
import sys; sys.path.insert(0, "src")
from gitskills.db import connect
con = connect()
con.sql("SELECT location_class, count(*) n FROM artifacts GROUP BY 1 ORDER BY n DESC").show()
```

## Reproducing the results

Run each script from the repo root. Outputs go to `results/<rq folder>/` (git-ignored). The figures used in the
report are copied from there into `paper/figures/` by hand and committed.

```bash
python analysis/rq1_staleness/run.py             # needs artifacts, repos
python analysis/rq1_staleness/tool_staleness.py  # needs artifacts; EOL data cached in eol_cache.json
python analysis/rq1_staleness/tool_staleness.py --all-skills  # robustness check on all distinct skills
python analysis/rq1_staleness/copy_lag.py        # needs artifacts, repos; source versions cached in upstream_versions.csv
python analysis/rq1_staleness/model_staleness.py # needs artifacts; retirement dates in model_retirements.csv
mkdir -p results/rq2_modified_copies
python analysis/rq2_modified_copies/rq2_full.py | tee results/rq2_modified_copies/full_run.log           # needs artifacts, repos; slowest, run first
python analysis/rq2_modified_copies/refine_full.py | tee results/rq2_modified_copies/refine_full.log      # needs full_flags.csv
python analysis/rq2_modified_copies/bootstrap_groups.py | tee results/rq2_modified_copies/bootstrap_groups.log
python analysis/rq2_modified_copies/flag_concentration.py | tee results/rq2_modified_copies/flag_concentration.log
python analysis/rq2_modified_copies/campaign.py | tee results/rq2_modified_copies/campaign.log           # needs artifacts; runs five steps in order
python analysis/rq2_modified_copies/check_parts.py | tee results/rq2_modified_copies/check_parts.log     # needs artifacts
python analysis/rq2_modified_copies/parent_sensitivity.py   # report numbers come from the first 7 of 31 parts (see note below)
python analysis/rq2_modified_copies/validation_evidence.py  # same; prints evidence for the manual labels
python analysis/rq3_bundled_scripts/run.py          # needs artifacts, artifact_siblings; audit labels in audit_labeled.csv
python analysis/rq3_bundled_scripts/plot_figures.py # regenerates RQ3 figures from results/rq3_bundled_scripts/
```

Every table and figure in the report, and where it comes from:

| Report item                                                                      | Script                                                  | Output file                                                |
| -------------------------------------------------------------------------------- | ------------------------------------------------------- | ---------------------------------------------------------- |
| Table `tab:rq1-repo` (RQ1 repo staleness, all-skills column)                     | `analysis/rq1_staleness/run.py`                         | `results/rq1_staleness/repo_staleness_summary.csv`         |
| Table `tab:rq1-repo` (old-enough and each-repo-once columns)                     | `analysis/rq1_staleness/run.py`                         | `results/rq1_staleness/repo_staleness_age_conditioned.csv` |
| Not in report (RQ1 gap histogram)                                                | `analysis/rq1_staleness/run.py`                         | `results/rq1_staleness/repo_gap_hist.png`                  |
| Table `tab:rq1-tool` (RQ1 tool staleness, any mention and newest-version rows)   | `analysis/rq1_staleness/tool_staleness.py`              | `results/rq1_staleness/tool_staleness_summary.csv`         |
| Text, Results RQ1 (copied vs. rest: Fisher's exact, Mann-Whitney U)              | `analysis/rq1_staleness/tool_staleness.py`              | `results/rq1_staleness/tool_copied_vs_rest.csv`            |
| Text, Threats to Validity RQ1 (extraction precision)                             | `analysis/rq1_staleness/tool_staleness.py`              | `results/rq1_staleness/tool_precision.csv`                 |
| Table `tab:rq1-tool` (instructs row)                                             | `analysis/rq1_staleness/tool_staleness.py`              | `results/rq1_staleness/tool_instruction_estimate.csv`      |
| Figure `fig:rq1-tool-lag`, appendix (copy `paper/figures/rq1_tool_lag_hist.png`) | `analysis/rq1_staleness/tool_staleness.py`              | `results/rq1_staleness/tool_lag_hist.png`                  |
| Text, Results RQ1 (all-skills robustness, chi-square)                            | `analysis/rq1_staleness/tool_staleness.py --all-skills` | `results/rq1_staleness/tool_staleness_all_skills.csv`      |
| Table `tab:rq1-copies` (RQ1 outdated copies)                                     | `analysis/rq1_staleness/copy_lag.py`                    | `results/rq1_staleness/copy_lag_summary.csv`               |
| Text, Results RQ1 (outdated copies, 30/90-day and per-repo shares)               | `analysis/rq1_staleness/copy_lag.py`                    | `results/rq1_staleness/copy_lag_sensitivity.csv`           |
| Text, Results RQ1 (outdated copies in active repos)                              | `analysis/rq1_staleness/copy_lag.py`                    | `results/rq1_staleness/copy_lag_by_repo_activity.csv`      |
| Text, Results RQ1 (retired AI models)                                            | `analysis/rq1_staleness/model_staleness.py`             | `results/rq1_staleness/model_staleness_summary.csv`        |
| Text, Results RQ1 (retired models, median shutdown 24 days before snapshot)      | `analysis/rq1_staleness/model_staleness.py`             | `results/rq1_staleness/model_went_stale_exposure.csv`      |
| Text, Results RQ1 (retired models, copied vs. rest: Fisher's exact)              | `analysis/rq1_staleness/model_staleness.py`             | `results/rq1_staleness/model_copied_vs_rest.csv`           |
| Table `tab:rq2-rates` (RQ2 pooled command-flag rates, groups, modified copies)       | `analysis/rq2_modified_copies/rq2_full.py`              | `results/rq2_modified_copies/full_summary.csv`             |
| Table `tab:rq2-rates` (group-bootstrap CIs and top-minus-random difference)          | `analysis/rq2_modified_copies/bootstrap_groups.py`      | `results/rq2_modified_copies/bootstrap_groups.log`         |
| Table `tab:rq2-rates` caption (benchmark excluded), text (unique pairs, groups with a flag) | `analysis/rq2_modified_copies/refine_full.py`    | `results/rq2_modified_copies/refine_full.log`, `unique_flagged_changes.csv` |
| Table `tab:rq2-conc` (rate without the top 1, 3, 5 flag-groups), text (flag types)   | `analysis/rq2_modified_copies/flag_concentration.py`    | `results/rq2_modified_copies/flag_concentration.log`       |
| Text, Results RQ2 (threshold sensitivity 0.5 / 0.6 / 0.8)                            | `analysis/rq2_modified_copies/rq2_full.py`              | `results/rq2_modified_copies/full_summary.csv`             |
| Text, Results RQ2 (templated lure, clean siblings, direction)                        | `analysis/rq2_modified_copies/campaign.py`              | `results/rq2_modified_copies/parent_free_scan.csv`, `clean_sibling.csv`, `campaign_direction.csv` |
| Text, Results RQ2 (parent-rule sensitivity, first 7 parts)                           | `analysis/rq2_modified_copies/parent_sensitivity.py`    | `results/rq2_modified_copies/parent_robust_summary.csv`    |
| Text, Results RQ2 (manual checks: 100 command lines, 30 URL flags)                   | `analysis/rq2_modified_copies/validation_evidence.py`   | terminal output (labels summarized in `analysis/rq2_modified_copies/FINDINGS.md`) |
| Text, Threats RQ2 (parts follow crawl order, history coverage by part)               | `analysis/rq2_modified_copies/check_parts.py`           | `results/rq2_modified_copies/check_parts.log`              |
| Table `tab:rq3-tiers` (RQ3 capability breakdown & copy spread)                      | `analysis/rq3_bundled_scripts/run.py`          | `results/rq3_bundled_scripts/copy_spread_summary.csv`      |
| Table `tab:rq3-extensions` (RQ3 bundled scripts by extension)                       | `analysis/rq3_bundled_scripts/run.py`          | `results/rq3_bundled_scripts/scripts_by_extension.csv`     |
| Text, Results RQ3 (top 1% copied vs. random sample)                                 | `analysis/rq3_bundled_scripts/run.py`          | `results/rq3_bundled_scripts/top_vs_random_comparison.csv` |
| Text, Results RQ3 (Mann-Whitney U, Kruskal-Wallis, Chi-square tests)                | `analysis/rq3_bundled_scripts/run.py`          | `results/rq3_bundled_scripts/statistical_tests.csv`        |
| Text, Methodology RQ3 (60-script manual audit accuracy & Cohen's kappa)             | `analysis/rq3_bundled_scripts/run.py`          | `results/rq3_bundled_scripts/audit_agreement.csv`          |
| Figure `fig:rq3-tiers` (committed copy `paper/figures/rq3_tier_breakdown_paper.pdf`) | `analysis/rq3_bundled_scripts/plot_figures.py` | `results/rq3_bundled_scripts/rq3_tier_breakdown_paper.pdf` |

Note: the report's parent-rule sensitivity and manual-check numbers for RQ2 (`parent_sensitivity.py`,
`validation_evidence.py`) were produced with only the first 7 of 31 `artifacts` parts downloaded
(`python scripts/download_data.py --tables artifacts --parts 7`, about 48% of rows). Run them on that slice to
reproduce the reported values; on the full download the numbers differ.

To build the report: `cd paper && latexmk -pdf main.tex`.

## Layout

```
scripts/         data download (download_data.py) and a quick look at the data (explore.py)
src/gitskills/   shared code (DuckDB loader, paths)
analysis/        one folder per RQ (rq1_staleness, rq2_modified_copies, rq3_bundled_scripts); see analysis/README.md
paper/           LaTeX source of the report (sections/, figures/, refs.bib)
data/            downloaded dataset (git-ignored)
results/         generated tables and figures (git-ignored; final figures are copied to paper/figures/)
```

## Team

| Name       | RQ                   |
| ---------- | -------------------- |
| Ian Mei    | RQ1 (repo staleness) |
| Ethan Ryan | RQ1 (tool staleness) |
| Euba       | RQ2                  |
| Chloe      | RQ3                  |

What each member did is in the contributions statement, an appendix of the report.
