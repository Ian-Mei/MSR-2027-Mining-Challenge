# Analysis

One folder per research question. Run every script from the repo root; outputs go to `results/<folder>/`
(git-ignored). Each folder's README describes the method, the scripts, the committed input files and every output.
Which report table or figure each output becomes is in the [root README](../README.md#reproducing-the-results).

| Folder | RQ | Scripts |
| --- | --- | --- |
| [rq1_staleness/](rq1_staleness/) | RQ1: How often do skills become outdated relative to the projects and tools they describe? | `run.py`, `tool_staleness.py`, `copy_lag.py`, `model_staleness.py` |
| [rq2_modified_copies/](rq2_modified_copies/) | RQ2: Do modified copies of widely reused skills introduce command execution or network access absent from the original? | `rq2_full.py`, `refine_full.py`, `bootstrap_groups.py`, `flag_concentration.py`, `campaign.py`, `check_parts.py`, `parent_sensitivity.py`, `validation_evidence.py` |
| [rq3_bundled_scripts/](rq3_bundled_scripts/) | RQ3: How often do skills bundle executable files, and how widely are these skills copied? | `run.py`, `plot_figures.py` |

Static analysis only: no script from the dataset is ever executed.
