# RQ3: Bundled scripts

**Owner:** Chloe

**Question:** How often do skills bundle executable files, and how widely are these skills copied?
Planned experiment: [project plan](../../docs/project_plan.md#experiments).

## First thing to check

Does `artifact_siblings` include the scripts' contents, or only paths and flags? Run `run.py` after downloading the
table.

**Verified:** The Parquet table includes `content`, `content_fetched`, and `skipped_reason`, so scripts are classified directly from the pinned Hugging Face snapshot without scraping GitHub. Skills whose bundled scripts lack fetched text (`9,169` distinct skills; `0.49%`) are reported separately as `uninspectable`.

**Never execute a script from the dataset.**

## Done when

- [x] Full `artifacts` and `artifact_siblings` tables processed via `run.py` with zero script execution (~12 min runtime).
- [x] Prevalence of bundled scripts computed across all `1,877,981` distinct skills and broken down by extension (13 script extensions).
- [x] Per-language static classifier (Python AST + comment-stripped regex) assigns every scripted skill its highest capability tier (`read_only`, `modify_system`, `use_network`, or `uninspectable`).
- [x] Stratified 60-script manual audit completed (`audit_labeled.csv`) with accuracy, per-tier precision/recall, and Cohen's κ computed (`audit_agreement.csv`).
- [x] Copy-spread comparisons evaluated with Mann-Whitney U (with rank-biserial effect sizes), Kruskal-Wallis across tiers, and a Chi-square test comparing top-1% copied skills ($\ge 17$ copies) against a `10,000`-skill random sample.

## Tasks

- [x] Share of skills with bundled scripts, by extension (.sh, .py, .js, ...)
- [x] Copy counts for skills with vs. without scripts
- [x] Static classifier: read-only / modifies files or system / uses network (rules per language)
- [x] Hand-check a sample of classified scripts; report agreement
- [x] Compare copy spread across the three groups (with a statistical test, for example Mann-Whitney U)
- [x] Top-copied skills vs. random sample, reported separately, with a statistical test
- [x] `FINDINGS.md`: answer, numbers, charts, threats to validity

## Files

- `run.py`: Main RQ3 pipeline. Streams all 45 `artifact_siblings` Parquet parts, classifies `1,226,328` scripts statically, runs statistical tests, scores `audit_labeled.csv`, and writes tables/figures to `results/rq3_bundled_scripts/`.
- `plot_figures.py`: Regenerates report/slide-styled figures directly from the CSV outputs in `results/rq3_bundled_scripts/`.
- `audit_labeled.csv`: Manually audited stratified sample of 60 scripts (20 per tier) with ground-truth `manual_category` labels and error notes.
- `FINDINGS.md`: Summary of RQ3 findings, tables, statistical tests, audit results, and threats to validity.

## Reproducibility

- Both DuckDB queries in `run.py` use `ORDER BY`, so the seeded random sample (`SEED = 42`) and the audit reservoir
  sample are identical on every run. Without a fixed order, DuckDB's multithreaded scans return rows in a different
  order each run and the same seed picks different skills.
- The reported numbers were produced with Python 3.14 (the repo `.venv`). Python scripts are classified with
  `ast.parse`, whose accepted syntax changes between Python versions, so another version can move a handful of skills
  between tiers.
- `audit_sample.csv` from the current code is not the sample Chloe hand-labelled (that sample came from an unordered
  run). The reported audit agreement is computed from the committed `audit_labeled.csv`, so it does not change.

## Outputs (in `results/rq3_bundled_scripts/`)

List every file your script writes. Which report table or figure each becomes goes in the
[root README](../../README.md#reproducing-the-results).

| File | Contents |
| --- | --- |
| `scripts_by_extension.csv` | Bundled script file counts, distinct skill counts, and share of all skills per extension |
| `copy_spread_summary.csv` | Skill counts, shares, median/p95/max copy counts, and % copied ≥ 2× across all groups and tiers |
| `statistical_tests.csv` | Mann-Whitney U (with rank-biserial $r$), Kruskal-Wallis, and Chi-square test statistics and $p$-values |
| `top_vs_random_comparison.csv` | Script bundling and capability-tier rates for top-1% copied skills ($\ge 17$ copies) vs. `10,000`-skill random sample |
| `uninspectable_reasons.csv` | Breakdown of `skipped_reason` values for scripts with missing/empty content |
| `audit_sample.csv` | Deterministic (`SEED=42`) stratified 60-script sample exported for manual auditing |
| `audit_agreement.csv` | Overall accuracy, Cohen's $\kappa$, and per-tier precision/recall comparing classifier predictions against `audit_labeled.csv` |
| `rq3_tier_breakdown.png` | Horizontal bar chart of scripted skills by highest capability tier (also `_transparent.png` for slides) |
| `rq3_tier_breakdown_paper.pdf` | Report version of the tier chart (grayscale, Computer Modern font); copied to `paper/figures/` for Figure `fig:rq3-tiers` |
| `rq3_top_vs_random.png` | Grouped bar chart comparing script bundling rates in top-1% copied skills vs. random sample |
| `rq3_script_extensions.png` | Bar chart of distinct skills bundling the top script extensions |
| `rq3_copy_spread_by_tier.png` | Log-scale box plot of copy counts per distinct skill across capability tiers |
| `rq3_reuse_rate_by_tier.png` | Bar chart of % distinct skills copied ≥ 2× by capability tier |
