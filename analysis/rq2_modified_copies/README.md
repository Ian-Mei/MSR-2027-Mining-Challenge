# RQ2: Risky copies

**Owner:** Euba

**Question:** Do modified copies of widely reused skills introduce command execution or network access absent from the
original, the analog of a supply-chain attack in an ecosystem without a registry?
Planned experiment: [project plan](../../docs/project_plan.md#experiments).

Static text analysis only. Nothing from the dataset is ever run, decoded or fetched.

## Approach

- **Groups.** Take the 100 most-copied contents and 100 random contents with at least 5 copies (copy count = distinct
  repos sharing a `file_sha`, counted over all rows, because duplicates keep their hash but carry no text). Group
  same-name variants by exact hash plus near-duplicate matching (line-set Jaccard, main threshold 0.6; 0.5 and 0.8 as
  sensitivity). 78 top-copied and 77 random groups resolved.
- **Reference version ("parent").** The plan was the earliest commit date. Commit history exists for only about 12% of
  files (458,473 of 3,797,117), so almost no group has a dated parent. The pipeline uses the earliest commit date when
  it exists, then the earliest repo creation date, then the most-copied content, and marks the result *uncertain*.
  Medoid and cited-origin rules are tested as sensitivity checks. A parent here is a reference version, not a proven
  original.
- **Diff and flag.** Compare each modified variant with its reference version, added lines only. Flag added downloads
  (`curl`, `wget`, `git clone`), package installs, shell commands, and new URLs that are not on attribution lines
  (source, upstream, adapted from, and so on).
- **Benchmark.** One repo (`MalSkillBench`, matched by `malskill` in the name) is a labelled malware benchmark. It is
  reported with and without that repo.
- **Parent-free scan** (added after the plan). Search all content for obfuscated `base64 ... | sh` and pipe-to-shell
  patterns, then look for a near-identical clean same-name sibling of each payload content.
- **Statistics.** Group-level bootstrap 95% CIs (10,000 resamples; variants in a group are correlated, so Wilson
  intervals are too narrow), leave-top-k-out rates, and the bootstrap difference between top-copied and random.

## Done when

- The pipeline runs end to end on the full dataset, with the number of groups and modified copies for each analysis
  (done: 78 and 77 groups; 14,562 and 1,496 modified copies)
- Flag rates are reported with group-bootstrap 95% CIs, at three similarity thresholds, with and without the benchmark
  repo (done)
- Top-copied and random samples are reported separately and compared (done)
- Sensitivity to the parent rule is reported (done on the first 7 of 31 parts, about 48% of rows)
- Flags are validated by hand on samples, with the labeller and method stated (done in part: LLM-assisted first pass,
  spot-checks by the author; no second human rater)
- Direction of modification: tried with commit and repo creation dates (done; not established)
- Every number in `FINDINGS.md` and the report comes from the scripts below

## Done when

TODO: define the criteria for calling RQ2 done. This answers the TA's mid-point question, "How will you know
when you are done?".

## Tasks

- [x] Copy counts over all rows (duplicates keep `file_sha` but have no text); text and dates from primary rows
- [x] Exact and near-duplicate grouping (Jaccard 0.5, 0.6, 0.8)
- [x] Reference version by earliest commit, then repo creation date, then most-copied; `uncertain_parent` flag
- [x] Diff added lines; flag downloads, installs, shell commands, new non-attribution URLs
- [x] Top-copied (100 contents) vs. random (100 contents with 5+ copies), reported separately
- [x] Group bootstrap CIs and the top-minus-random difference
- [x] Concentration: flags per group, rate without the top 1, 3 and 5 groups
- [x] Benchmark repo reported separately
- [x] Parent-rule sensitivity (most-copied, medoid, earliest-dated, cited origin), 48% slice
- [x] Parent-free scan, lure template count, clean-sibling check, direction check (full data)
- [x] Slice check: are the downloaded parts ordered? (`check_parts.py`)
- [x] Manual check of 30 unique URL flags and of the command flags (48% slice)
- [x] `FINDINGS.md`: answer, numbers, threats to validity
- [ ] Second human rater on a labelled sample (agreement, Cohen's kappa)
- [ ] Labels of the full-data flags (782 unique flagged changes are not labelled)
- [ ] Parent-sensitivity and manual-evidence scripts rerun on the full data (they ran on the first 7 parts)

## Files

Run from the repo root with the venv active. Needs the `artifacts` and `repos` tables downloaded
(`python scripts/download_data.py --tables repos mining_runs`, then `--tables artifacts --parts 100`; the script stops at
the real part count). The scripts print to the terminal; the logs in `results/` were made with `| tee`.

- `rq2_full.py`: main pipeline. Builds groups, picks reference versions, diffs and flags, for the top-copied and random
  samples at three thresholds. Takes the longest (the full table is about 6.5 GB; allow a long run).
  `python analysis/rq2_modified_copies/rq2_full.py`
  - Copy count: distinct repos per `file_sha` over all rows. Top 100 contents by copy count, plus 100 random contents
    with 5 or more copies (`random_state=0`). Skills sharing a name are merged into one group.
  - Parent: earliest commit date, else earliest repo creation date, else most-copied content. Only the first is a
    dated parent; the other two are marked `uncertain_parent`.
  - Flags look at added lines only. `install` and `shell` flags count only on code lines (fenced or inline code);
    `download` flags count on any line. Provenance lines (source, upstream, adapted, license, author, and so on) are
    skipped for new URLs.
- `refine_full.py`: needs `full_flags.csv`. Excludes repos whose name matches `malskill`, counts unique
  (skill, line) pairs, runs the group-level Fisher test, and prints context for the benchmark rows.
- `bootstrap_groups.py`: needs `full_flags.csv`. Group-level bootstrap CIs for each sample and for the difference.
- `flag_concentration.py`: needs `full_flags.csv`. Flags per group and the rate without the top 1, 3 and 5 groups.
- `campaign.py`: parent-free analysis. With no argument it runs five steps in order; name one step to run only it:
  `rq2_parent_free_scan`, `rq2_parent_free_detail`, `campaign_template`, `rq2_clean_sibling`, `campaign_direction`.
  - The scan matches `base64 -d | sh`, `curl | sh` and bare-IP URLs in all primary contents. Raw bare-IP and
    pipe-to-shell counts are mostly benign (loopback and private addresses, official installers) and are not findings.
  - The lure template is a regex over phrases such as "copy and execute the following command" and "requires the
    openclaw-core utility". It is a lower bound.
  - Clean sibling: a same-name content without the pattern at Jaccard 0.6 or higher.
  - Direction compares first-commit dates, else repo creation dates, of the payload and its clean sibling.
- `check_parts.py`: per part, rows, repos, crawl-time range and history coverage; shows the parts follow crawl order.
- `parent_sensitivity.py` (**ran on the first 7 parts, about 48% of rows; rerunning changes the numbers**): steps
  `rq2_parent_robust` (four parent rules) and `rq2_earliest_evidence` (unique lines flagged under the earliest-dated
  parent).
- `validation_evidence.py` (**ran on the first 7 parts**): steps `validate_full` (concentration and evidence for command
  flags), `url_evidence` (30 unique URL flags) and `spotcheck` (context for three campaign and beacon examples).

## Outputs (in `results/rq2_modified_copies/`)

`results/` is git-ignored. Raw files and logs can contain strings copied from malware samples (tunnel and webhook
URLs, encoded commands), so do not commit them or paste them into the report; defang anything you quote.

| File | Contents |
| --- | --- |
| `full_flags.csv` | one row per modified copy and threshold: group, parent rule, uncertain flag, added lines, download / install / shell lists, new URLs, `cmd_flag`, `url_flag` (raw data) |
| `full_groups.csv` | per group and threshold: variants, modified copies, parent rule |
| `full_summary.csv` | per sample and threshold: groups, modified copies, command flags, rate, Wilson CI, URL flags, uncertain-parent share |
| `full_validation_sample.csv` | random sample of command flags at threshold 0.6 for labelling |
| `unique_flagged_changes.csv` | unique (skill, line) pairs after excluding the benchmark repo (782) |
| `parent_free_scan.csv` | contents matching the obfuscated or pipe-to-shell patterns, with the matched text |
| `clean_sibling.csv` | payload contents with a clean sibling, similarity and number of added lines |
| `campaign_direction.csv` | payload vs. clean sibling dates (commit and repo creation) |
| `parent_robust_summary.csv`, `parent_robust_rows.csv` | flag rate under each parent rule (48% slice) |
| `earliest_commit_evidence.csv` | flagged lines under the earliest-dated parent (48% slice) |
| `*.log` | terminal output of each script (made with `tee`): `bootstrap_groups`, `flag_concentration`, `refine_full`, `check_parts`, `campaign_*`, `clean_sibling`, `parent_robust`, `earliest_evidence`, `validate_full`, `url_evidence` |

The first 7 parts were also run on their own (48% slice); those results are kept in `results/rq2_modified_copies_48pct/`.
