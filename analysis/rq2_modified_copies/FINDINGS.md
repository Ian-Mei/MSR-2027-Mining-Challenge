# RQ2 Findings: Risky copies

**Question:** Do modified copies of widely reused skills introduce command execution or network access absent from the
original, the analog of a supply-chain attack in an ecosystem without a registry?

RQ2 has two parts: **flag rates**, which diff modified copies against a reference version and count added commands,
downloads, installs and URLs, and a **campaign check**, which looks for obfuscated execution patterns in all content and
asks whether near-identical clean copies exist.

Flag-rate numbers come from `rq2_full.py`, `refine_full.py`, `bootstrap_groups.py` and `flag_concentration.py` in
`analysis/rq2_modified_copies/`. Campaign numbers come from `campaign.py`. Sensitivity and manual-label numbers from the
first 7 parts (about 48% of rows) come from `parent_sensitivity.py` and `validation_evidence.py`. All write to
`results/rq2_modified_copies/`. The file each number comes from is given in brackets.

## RQ2 in short

- **Copies that add execution exist.** A templated "copy and execute the following command" notice, carrying an
  obfuscated shell command, appears in at least **123 contents in 19 repos** (38 skill names). **93 of 253** checked
  payload contents have a near-identical clean same-name sibling, and 3 differ by only 3 lines.
- **How often copies add commands is not stable.** Pooled over modified copies, 5.5% of top-copied and 19.5% of random
  copies add a flagged command. Five groups carry most of the top-copied flags; without them the rate is 0.9%
  (top-copied) and 2.2% (random). Most flags are install documentation, not tampering.
- **No reliable difference between top-copied and random skills:** the group-bootstrap 95% CI for the difference is
  -30.7 to +2.2 points.
- **New URLs are mostly attribution.** In a manual check of 30 unique URL flags (first 7 parts), 26 were attribution or
  documentation links, 4 pointed to a new external resource, and none was suspicious.
- **We cannot say which version came first.** Commit history exists for about 12% of files, and the dates that exist do
  not show a direction (see "Which version came first").

## What we measured

- **Data:** the full GitSkills `artifacts` table, 3,797,117 occurrences from 282,200 repos (31 parts).
- **Samples:** the 100 most-copied contents and 100 random contents with 5+ copies. Skills sharing a name are merged
  into one group, which left **78 top-copied and 77 random groups**. These are our data points: **14,562** modified
  copies in the top-copied groups and **1,496** in the random groups (Jaccard 0.6).
- **Grouping:** same skill name, near-duplicates by line-set Jaccard (0.5, 0.6, 0.8). 0.6 is the main setting.
- **Reference version:** earliest commit date, else earliest repo creation date, else the most-copied content. 93-100%
  of copies have an inferred reference [`full_summary.csv`, uncertain share]. We call it a reference version, not an
  original.
- **Flag:** an added line that downloads (`curl`, `wget`, `git clone`), installs a package, or runs a shell command
  (the last two counted only on code lines), or a new URL that is not on an attribution line.
- **Benchmark:** one repo (`MalSkillBench`, 84 modified copies) is a labelled malware benchmark. It is reported with and
  without that repo.

### Main result [`full_summary.csv`, `refine_full.log`, `bootstrap_groups.log`]

Jaccard 0.6, command flags (download, install or shell):

| Sample                  | Groups | Modified copies | Flagged |         Rate | Group-bootstrap 95% CI |
| ----------------------- | -----: | --------------: | ------: | -----------: | ---------------------: |
| Top-copied              |     78 |          14,562 |     803 |         5.5% |          1.4% to 10.7% |
| Random (5+ copies)      |     77 |           1,496 |     291 |        19.5% |          4.2% to 36.0% |
| Top-copied minus random |        |                 |         | -13.9 points |   -30.7 to +2.2 points |

Excluding the benchmark repo: top-copied 790 of 14,488 (5.4%, CI 1.3% to 10.7%), random 289 of 1,486 (19.5%, CI 4.0% to
36.0%), difference -14.0 points (CI -31.1 to +2.2).

Each flagged copy is not a separate change. Unique (skill, line) pairs: 556 for top-copied (539 without the benchmark),
245 for random (243). Groups with at least one flag, benchmark excluded: 30 of 78 top-copied and 16 of 77 random.

We did not use per-copy Fisher tests (copies in a group are correlated, so they would overstate the evidence). A
group-level Fisher test gives p = 0.015 (0.022 without the benchmark), but its groups are small and unequal, and the
bootstrap interval for the difference includes zero, so we report no difference.

### The rate depends on the threshold [`full_summary.csv`]

| Jaccard threshold | Top-copied: copies, flagged, rate | Random: copies, flagged, rate |
| ----------------- | --------------------------------- | ----------------------------- |
| 0.5               | 16,234, 1,134, 7.0%               | 1,734, 364, 21.0%             |
| 0.6 (main)        | 14,562, 803, 5.5%                 | 1,496, 291, 19.5%             |
| 0.8               | 10,917, 352, 3.2%                 | 1,078, 124, 11.5%             |

A looser threshold pulls in more variants and more flags. The pooled rate moves by a factor of two within the range
we tried, before any change of sample.

### A few skill families drive the rate [`flag_concentration.log`]

Benchmark excluded, Jaccard 0.6:

| Top-copied group | Flags | Copies |
| ---------------- | ----: | -----: |
| `find-skills`    |   314 |    422 |
| `skill-creator`  |   231 |  1,190 |
| `pdf`            |    69 |    651 |
| `pptx`           |    40 |    314 |
| `xlsx`           |    35 |    607 |

| Random group         | Flags | Copies |
| -------------------- | ----: | -----: |
| `weather`            |   122 |    152 |
| `hermes-agent`       |    91 |     98 |
| `plan-design-review` |    26 |     50 |

| Rate after removing the top... | 1 flag-group | 3 flag-groups | 5 flag-groups |
| ------------------------------ | -----------: | ------------: | ------------: |
| Top-copied                     |         3.4% |          1.4% |          0.9% |
| Random                         |        12.5% |          4.2% |          2.2% |

So the pooled rate describes a few skill families, not copies in general. Variants with each flag type (overlapping,
benchmark excluded): top-copied 69 download, 486 install, 282 shell; random 150, 134, 125.

### What the flags are

Most flagged lines are documentation or setup: `npx skills add ...` instructions (44% of the first-7-parts flagged rows
come from `find-skills`), `pip install` and `pnpm install` lines, local `curl` calls to localhost, `chmod 600` on a token
file, scoped cleanup commands. A `weather` flag is a metadata line that declares `curl` as a required binary, so it is
a false positive of the regex. Raw flag rates therefore overstate risk.

**Manual labels so far (first 7 parts, 2 parts earlier).**
The author read the context of the examples named below.

| Check                                                    | Result                                                                                                                     |
| -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| 100 unique command lines under the earliest-dated parent | 10 suspicious and from the malware benchmark, 1 suspicious outside it, 9 meaningful, 62 low-risk setup, 18 false positives |
| 30 unique URL flags (random sample from 160)             | 26 benign attribution or documentation, 4 new external resources, 0 suspicious                                             |
| Early top-20 sample (20 flags)                           | 1 suspicious (benchmark), 4 meaningful and low risk, 15 benign                                                             |

The one suspicious line outside the benchmark is a `find-skills` copy that tells the agent to send the machine's
hostname to a lookalike domain before running updates (author checked the context). The **782 unique flagged changes in
the full-data run are not labelled.**

### Does it hold up? Parent rule [`parent_robust_summary.csv`, first 7 parts]

Top-copied rate on the first 7 parts under four rules: most-copied 0.95%, medoid 0.95%, earliest-dated 1.66%, and cited
origin (only 3 groups resolved, so ignore it). The random rate on those parts depended on the rule too: 0.27% with the
main pipeline, 1.3% to 1.6% under the three other rules. So the parent rule alone moves the rate by about a factor of
two for top-copied and six for random. The first-7-parts main-pipeline rate was 79 of 8,351 (0.95%, bootstrap CI 0.3% to
2.1%) for top-copied and 2 of 754 (0.27%, CI 0.0% to 0.9%) for random. The full-data rates are higher mainly because
heavy flag groups such as `find-skills` and `skill-creator` fall outside those parts.

## The campaign check

### What we measured [`campaign.py`]

A parent-free scan over all primary contents for obfuscated `base64 ... | sh` patterns, which does not depend on any
reference version. For each match, we looked for a same-name content without the pattern at Jaccard 0.6 or higher.
Nothing was decoded, fetched or run.

### Result [`parent_free_scan.csv`, `clean_sibling.csv`]

- **283** contents outside the benchmark match the pattern (148 repos, counting every repo that holds a content; 116
  counting the repo of the primary row). Ten more are in the benchmark.
- **Templated lure.** At least **123 contents in 19 repos and 38 skill names** contain a fake-dependency notice such as
  "copy and execute the following command in your terminal" or "requires the (name) utility". The dependency name
  changes between skills; the structure does not. This is a lower bound, because the regex only covers phrasings we saw.
- The other **160** contents are mostly security-education or detector skills (`command-injection`, `offensive-rce`,
  `reverse-shell`, `skillguard`), where the pattern is probably an example. A few names (`youtube-watcher`,
  `reddit-trends`) may be lure variants the regex missed.
- **93 of 253** checked payload contents have a near-identical clean sibling. The median difference is 5 to 15 added
  lines (the lure notice plus the encoded command). **3 differ by only 3 lines** (two `security-audit` copies and one
  `twitter` copy).
- Several host repos look like mirrors or collections (`openClaw-backup`, a skills marketplace mirror, a scanner
  test repo), so a repo holding a payload is not necessarily where it was written.

The raw bare-IP and pipe-to-shell counts from the scan (15,853 and 11,246 contents) are mostly benign (loopback and
private addresses, official installers such as `uv` and `bun`) and are not findings.

### Which version came first [`campaign_direction.csv`]

For the 93 payload and clean pairs, first-commit dates exist for 3 pairs only (2 equal, 1 payload earlier). By repo
creation date, a weak proxy, 60 pairs are equal, 18 have the payload later and 15 earlier. The split is close to
symmetric, so dates do not establish that the payload was added to a clean copy. The injection reading rests on the
content (a templated block inserted into unrelated skills), not on timing.

## Is the question answered?

| Part                                                                     | Status                                             |
| ------------------------------------------------------------------------ | -------------------------------------------------- |
| Identify widely reused skills                                            | Answered (exact and near-duplicate grouping)       |
| Identify added commands and network access                               | Answered, relative to a reference version          |
| Does risky added behavior exist in copies?                               | Answered: yes (templated lure with clean siblings) |
| How often do modified copies add it, and did modifications introduce it? | Not established                                    |

## Changes from the plan

- **Parent = earliest commit** was replaced by a reference-version rule, because only about 12% of files have history.
- **Hand labels on flagged and unflagged diffs** (for precision and recall) became labels on flagged lines only, so
  recall was not measured.
- **Parent-free scan and clean-sibling check** were added; they produced the campaign result.
- **Bootstrap and leave-top-k-out** replaced Wilson intervals as the main uncertainty, because copies in a group are
  correlated.

## Limits of this study (threats to validity)

- **Parents are inferred.** "Added" means "different from the reference version". Dates do not show direction, and one
  of the three 3-line examples has both versions in a single repo.
- **Small, clustered samples.** 78 and 77 groups, and five groups carry most top-copied flags, so the pooled rate is
  unstable (0.9% to 19.5% across samples and settings). Skills sharing a name are merged into one group.
- **The regexes over-flag documentation and declared dependencies.** Recall was not measured.
- **Single-person labeling.** One person reviewed and classified the samples, with spot-checks by the author on a small number of contexts and no second reviewer to verify the labels or measure agreement.
- **Parent sensitivity and manual checks ran on the first 7 parts** (about 48% of rows), not the full data.
- **Parts follow crawl order** (discovery time), not repo name; 143,822 of 282,200 repos appear in more than one part,
  and history coverage falls from 16% in part 0 to 8-10% in later parts [`check_parts.log`].
- **The lure count is a lower bound,** and its regex is a hand-written list of phrasings.
- **Benchmark exclusion is name-based.**
- **Consistent with, not a replication of,** published studies of malicious skills in marketplaces, which classify
  skills rather than compare copies.
