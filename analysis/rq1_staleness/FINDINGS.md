# RQ1 Findings: Staleness

**Question:** How often do skills become outdated relative to the projects and tools they describe?

RQ1 has two halves: **repo staleness** (Ian), which compares a skill with its own repo, and **tool staleness**
(Ethan), which compares a skill with the tools it names. Two smaller parts add to them: **outdated copies** of popular
skills, and **retired AI models**.

Repo staleness numbers come from `python analysis/rq1_staleness/run.py`. Tool staleness numbers come from
`python analysis/rq1_staleness/tool_staleness.py`. Outdated copies come from `copy_lag.py` and retired models from
`model_staleness.py`, in the same folder. All write to `results/rq1_staleness/`. The file each number comes from is
given in brackets.

## RQ1 in short

- **Against their own repo:** most skills are young, so few look stale yet (12.4% at 3 months). Among skills that
  already existed 3 months before the snapshot, **30%** were left untouched while their repo kept being pushed to for
  **more than 3 months** (24% counting each repo once), and 13.6% for more than 6 months.
- **Against the tools they name:** about **1 in 4** skills that name a specific tool version name one that is no
  longer supported (25.7%), and about **1 in 6** tell the agent to use it (16.5%). Few skills name an exact version
  at all (3.8%), so that is about 0.6% of all skills. Of the skills that mention an unsupported version, **88%** did so when it was already unsupported at their
  last edit.
- **Against the source they were copied from:** **59%** of exact copies of skills from four popular repos are a
  version the source had already replaced (37% if we only count versions replaced more than 30 days earlier). This
  part compares a copy with the project it came from, so it is the copied-skill case of "outdated relative to the
  project it describes".
- **Against the AI models they name:** **16%** of skills that name a model ID name one that has been shut down.
- **Copying:** heavily copied skills are more often stale on tools (34% vs. 25%, p < 0.001) and on AI models (21% vs.
  15%, p < 0.001).

## Repo staleness

### The short answer

The median gap between a skill's last edit and its repo's last push is about **16 days**. That does not mean skills
are kept up to date: 66% of skills were never edited after they were added, and most are only a few months old, so
there has been little time for a gap to grow. Among skills that already existed 3 months before the snapshot,
**30%** were left untouched while their repo kept being pushed to for more than 3 months, and **13.6%** for more than
6 months.

### What we measured

- **Skills studied:** 458,473 skills with commit history (`history_fetched = 1`), in 113,824 repos. These are
  our data points. The other 3,338,569 rows have no commit history and are skipped. GitSkills fetched history for
  almost all skills in standard locations, but only for a sample of about 11% of the others, so these are not a
  random sample of all skills.
- **Gap:** the repo's last push (`repos.pushed_at`) minus the skill's last commit (`artifacts.last_commit_at`),
  in days. A negative gap (skill edited after the recorded push) counts as 0.
- **Stale at T months:** the repo kept being pushed to for more than T months after the skill last changed.
  We report T = 3, 6 and 12.

### Main result, by where the skill lives [`repo_staleness_summary.csv`]

| Location class |      Skills |       Repos | Median gap (days) | 75th percentile (days) | Stale 3 mo | Stale 6 mo | Stale 12 mo |
| -------------- | ----------: | ----------: | ----------------: | ---------------------: | ---------: | ---------: | ----------: |
| canonical      |     272,686 |      58,554 |              15.1 |                   51.0 |      11.8% |      0.70% |      0.012% |
| skills-dir     |     121,175 |      46,147 |              14.5 |                   55.7 |      13.3% |      0.16% |      0.006% |
| other          |      64,612 |      14,981 |              26.2 |                   55.8 |      13.0% |      0.21% |      0.034% |
| **All**        | **458,473** | **113,824** |          **15.8** |               **53.1** |  **12.4%** |  **0.49%** |  **0.014%** |

We did not test whether the location classes differ. The raw 3-month shares are close (11.8% to 13.3%), but skills
cluster in repos, so a test over skills would overstate the evidence.

### Most skills are too young to judge [`repo_staleness_age_conditioned.csv`]

A skill written two months before the snapshot cannot be 6 months stale yet, so the raw rates above understate
staleness. Counting only skills whose first commit was at least T months before the snapshot (July 9, 2026):

| Threshold | Skills old enough |  Repos |                       Stale share | Each repo counted once |
| --------- | ----------------: | -----: | --------------------------------: | ---------------------: |
| 3 months  |           181,875 | 45,815 |                         **30.2%** |                  24.2% |
| 6 months  |            14,940 |  4,353 |                         **13.6%** |                  15.1% |
| 12 months |               119 |     75 | 51.3% (too few skills to rely on) |                  43.6% |

We choose skills by their first commit, not their last. Choosing by the last edit would drop old skills that were
edited recently, which are exactly the maintained ones, and would make staleness look higher (35.0% at 3 months).

**Figure:** `repo_gap_hist.png` shows the gap in months on a log scale, with lines at 3, 6 and 12 months.

### Limits of this half (threats to validity)

- **`pushed_at` counts pushes to any branch,** so a repo can look more active than its default branch is, which
  overstates staleness.
- **A repo that moved on is not proof the skill is wrong.** The repo may have changed code the skill doesn't
  describe. The gap shows a skill was left untouched while its repo kept changing, not that its content is wrong.
- **Abandoned repos.** If a whole repo stops, its skills stop with it and the gap stays small, so this measure
  does not count abandonment as staleness.
- **Most skills are young.** The 12-month rate rests on only 119 skills.
- **Big skill collections weigh a lot.** A few repos hold thousands of skills added in one commit (one adds 4,548),
  and they are often all stale. Counting each repo once lowers the 3-month share from 30.2% to 24.2%.
- **Not a random sample.** Commit history exists for almost all skills in standard locations but only a sample of
  the others (see "What we measured").
- **No copied vs. rest test yet** for this half (the tool half has one).

## Tool staleness

### The short answer

About **1 in 4** skills that name a specific version of a tool name a version that is **no longer supported**
(past its end-of-life date). Not every mention is an instruction, though. Some are just examples or history.
When we count only skills that actually tell the agent to use the old version, it is about **1 in 6**.

Most of the skills that mention an unsupported version were **already out of date at their last edit** (88%). Only a
small share (12%) were fine at their last edit and went out of date afterwards. Skills that are copied a lot (10 or more
copies) are **more likely to be out of date** than other skills.

### What we measured

- **Skills studied:** 458,137 distinct skills with commit history. 17,615 of them mention a specific version of
  one of the 43 tools we track (Python, Node.js, Next.js, Go, Ubuntu, and so on). 16,137 of those mention a tool
  that has end-of-life dates, so we can judge whether they are out of date. These 16,137 are our data points. The
  other 1,478 only mention React, which publishes no end-of-life dates.
- **Supported versions count as not stale.** A version with no end-of-life date yet (Vue 3.5, Tailwind 4, Go 1.26)
  is still supported, so the skill is judged and is not stale.
- **This is a small part of all skills:** only 3.8% (17,615) name an exact tool version, so the 16.5% below works out
  to about 0.6% of all skills.
- **Out of date ("stale"):** the skill names a version whose support had ended by the snapshot date
  (July 9, 2026). End-of-life dates come from endoflife.date and are saved in `eol_cache.json`.
- **We only count exact versions** in the main result ("Node 18", `python:3.9`). Mentions like "Node 18+" or
  "requires Python 3.8 or later" are minimums, not exact versions, and are reported separately.

### Main result: how many skills are stale [`tool_staleness_summary.csv`, `tool_instruction_estimate.csv`]

We report the result three ways, from loosest to strictest:

| Measure        | What counts                                                                                     | Stale skills                        | Share of 16,137                   |
| -------------- | ----------------------------------------------------------------------------------------------- | ----------------------------------- | --------------------------------- |
| Any mention    | Any old version anywhere in the skill                                                           | 4,143                               | **25.7%**                         |
| Newest version | Only if the skill names no newer version of the same tool                                       | 3,459                               | **21.4%**                         |
| Instructs      | Only if the skill tells the agent to use the old version (estimated from a hand-checked sample) | about 2,667 (95% CI 2,262 to 3,072) | **16.5%** (95% CI 14.0% to 19.0%) |

Why three numbers: a skill can name an old version without telling anyone to use it. For example, "migrate from
Node 16 to Node 20" names Node 16, but only as the starting point. The "newest version" rule removes most of these
cases. The "instructs" number comes from reading 100 stale skills by hand and checking whether each one really
tells the agent to use the old version.

### Born stale vs. went stale [`tool_staleness_summary.csv`]

Of the 4,143 stale skills (any mention):

- **Born stale: 3,647 (88%).** The version was already unsupported on the day of the skill's last edit. The old
  version may come from older docs, tutorials or model training data; we did not test where it came from.
- **Went stale: 491 (12%).** The version was still supported at the last edit, then lost support and the skill was
  never updated. This is the "nobody maintained it" case.
- 5 could not be placed (unknown timing).

Went stale is small partly because most skills are only a few months old, so there has been little time for
versions to expire after they were written.

### Which tools [`tool_staleness_summary.csv`]

Node.js is the biggest source: 1,282 of the 2,166 skills that name a Node version name an unsupported one (59%),
usually Node 18 or 20. Python is much better: only 200 of 2,306 (8.7%). Next.js sits in the middle at 479 of
2,165 (22%), and PostgreSQL is low (34 of 1,497, 2.3%). Go is at 74% (250 of 337) and Rust at 100% (123 of 123).

Per-tool shares mostly follow how long each tool supports a version: Rust supports only its newest release, and Go
its newest two, while Python supports each version for about five years. Ubuntu's 27% (224 of 819) comes mostly from
one repo of security-benchmark files (154 skills); without it Ubuntu is at 10.5%.

Node.js also explains most of the skills that went stale: 323 of the 491 (66%) went stale because of a Node version.

### How far behind: technical lag [`tool_mentions.csv`, `tool_lag_hist.png`]

Technical lag is the number of days between the release of the version a skill names and the newest release of
that tool at the snapshot.

- Across all 25,150 exact mentions, the **median lag is 672 days** (about 1.8 years).
- 59% of mentions are at least 1 year behind, and 17% are at least 3 years behind.
- For mentions that are past end-of-life, the median lag is 1,113 days (about 3 years).

**Figure:** `tool_lag_hist.png` shows the lag in years, with each bar split into past end-of-life, still
supported, and no end-of-life data.

### Copied skills vs. the rest [`tool_copied_vs_rest.csv`]

We compared skills copied 10 or more times (968 judgeable) with all other skills (15,169 judgeable).

| Measure                                                                                    | Copied 10+ | Rest     | Test                                       |
| ------------------------------------------------------------------------------------------ | ---------- | -------- | ------------------------------------------ |
| Stale, any mention                                                                         | 34.2%      | 25.1%    | Fisher's exact: odds ratio 1.55, p < 0.001 |
| Stale, newest version                                                                      | 27.2%      | 21.1%    | Fisher's exact: odds ratio 1.40, p < 0.001 |
| Median lag of the most outdated mention per skill (1,055 vs. 16,560 skills with a mention) | 742 days   | 728 days | Mann-Whitney U: p < 0.001                  |

Copied skills are more likely to be stale. On lag, the medians are only 2 weeks apart, but the copied group has more
skills far behind (mean 878 vs. 726 days; Hodges-Lehmann shift about 97 days).

### Is the extraction right? Precision [`tool_precision.csv`]

We checked 200 random mentions by hand to see whether each was really the tool and version we said it was.

- **97% correct overall** (200 checked).
- Exact mentions: 95.2% (125 checked). Minimum mentions: 100% (75 checked).
- **Stale exact mentions are less precise: 83%** (24 of 29, 95% CI 66% to 92%). Most errors are in stale mentions,
  for example a list number on the next line read as a version ("Express", then "2. Configure"). So the stale shares
  may be overstated by up to about a sixth.

### Robustness check: all skills [`tool_staleness_all_skills.csv`]

The main result only uses skills with commit history (needed for born vs. went). To check that this choice does
not change the picture, we also ran the stale rate on all 1,877,981 distinct skills.

- With history: 25.7% stale. Without history: 31.5% stale. All skills together: 29.9%.
- The difference is statistically significant (chi-square, p < 0.001), and skills without history are a bit
  more often stale. So our main number, if anything, **understates** staleness.

### Limits of this study (threats to validity)

- **One person labelled the samples.** The precision and "instructs" labels were done by one person, with no second
  labeller to check agreement.
- **The newest-version rule can miss real targets.** If a skill supports several versions on purpose ("must still
  work on Python 3.9", "Laravel 11 or 12"), the rule treats the older one as history and does not count it.
- **Bare major versions understate lag.** "Rails 8" is mapped to the newest Rails 8 release, so its lag is as small as
  it can be.
- **React has no end-of-life dates.** endoflife.date gives none for React, so React-only skills are left out of the
  stale share (they still count for lag).
- **Extraction errors are mostly in stale mentions** (83% precision there, see above), so the stale shares may be
  somewhat high.
- **Most skills are young.** Many skills are only a few months old, so "went stale" has had little time to happen.
  The 12% will likely grow over time.
- **Some edits are after the snapshot.** The crawl ran until late July 2026, so some skills were last edited after
  the July 9 snapshot. These are counted as born stale.
- **Only 43 tools.** Tools not on endoflife.date, and skills that name no version at all, are not measured.
- **Staleness without a version number is missed.** Retired AI models are covered in their own part below, but things
  like `actions/checkout@v2` are not, so tool staleness is a lower bound.
- **End-of-life dates can change.** They were saved from endoflife.date on December 13 and 14, 2026; fetching them again
  may change the results slightly.
- **"The rest" is not a random sample.** We compare copied skills with all other skills, and the copied group is small
  (968 judgeable skills).

### For the results slide

RQ1 gets one slide, shared with the repo half, and about 70 seconds (3:30 for three RQ slides). The tool half
should fit in about half of that.

- **Headline number:** about 1 in 4 skills that name a tool version name an unsupported one (25.7%). It drops to
  21.4% when we ignore old versions mentioned next to a newer one, and to about 16.5% when we count only skills that
  tell the agent to use it. 88% of the 4,143 that mention one were already outdated at their last edit.
- **Chart:** `tool_lag_hist.png` (how many years behind each mentioned version is, split by past end-of-life,
  supported, and no end-of-life data).
- **How we know it makes sense:** 97% of 200 hand-checked mentions were the right tool and version (83% of the
  stale ones), and the "instructs" number comes from reading 100 stale skills by hand.

## Outdated copies of popular skills

### The short answer

We took four popular source repos and checked copies of their skills in other repos. Of the exact copies we could
judge, **59%** are an older version that the source had already replaced by the snapshot. The typical outdated copy
is **2 versions and 66 days behind**. Nothing notifies a repo automatically when its copy falls behind; the
`skills` command-line tool can check for updates, but only when someone runs it.

### What we measured

- **Sources:** `anthropics/skills`, `obra/superpowers`, `vercel-labs/agent-skills` and
  `nextlevelbuilder/ui-ux-pro-max-skill`. From their git history we listed every version of every `SKILL.md`
  (389 versions, `upstream_versions.csv`).
- **Copies:** GitSkills stores each file's git hash, so a copy can be matched byte for byte to one source version.
- **Data points:** 28,776 (repo, skill) pairs in 7,273 repos. Several copies of a skill in one repo count once, and
  the pair is current if any of them is. 304 more pairs, whose skill the source has since removed, are left out.

### Main result [`copy_lag_summary.csv`]

| Source                               | Judged pairs |  Outdated | Median versions behind | Median days behind |
| ------------------------------------ | -----------: | --------: | ---------------------: | -----------------: |
| anthropics/skills                    |       11,827 |     37.6% |                      1 |                156 |
| obra/superpowers                     |       11,429 |     80.2% |                      3 |                 23 |
| vercel-labs/agent-skills             |        3,017 |     45.1% |                    7.5 |                129 |
| nextlevelbuilder/ui-ux-pro-max-skill |        2,503 |     76.8% |                      3 |                 18 |
| **All**                              |   **28,776** | **58.7%** |                  **2** |             **66** |

- **The most copied file in the dataset is an outdated one:** the old Anthropic `pdf` skill, with 1,409 copies,
  replaced on February 4, 2026.
- **Active repos have outdated copies too** [`copy_lag_by_repo_activity.csv`]: of the outdated copies whose version
  was replaced more than 30 days before the snapshot, **51%** are in repos that were still being pushed to more than
  30 days after the replacement.
- **Some were outdated on arrival:** at least 21% are in repos created after the version had been replaced.

### Does it hold up? [`copy_lag_sensitivity.csv`]

Two sources changed many skills about three weeks before the snapshot, which pushes the share up. Counting only
copies outdated for more than 30 days gives **36.8%**, and for more than 90 days **27.1%**. Counting each repo once,
the average share is 61.3%, so a few large repos do not drive the result.

### Limits of this part

- **Four sources, picked because they are popular.** The result describes copies of these, not all copied skills.
- **Exact copies only.** A copy that someone edited matches no version and is not counted (that is RQ2).
- **Outdated does not mean harmful.** Some updates are small, and some repos may keep an old version on purpose.
- **We don't know when a copy was made,** only which version it is.
- **Copies are as of the crawl** (July 9 to 20, 2026), while "current" means current on July 9.

## Retired AI models

### The short answer

Of the skills that name a specific AI model ID, **15.8%** (1,835 of 11,601) name at least one that its vendor had
already shut down by the snapshot. Calls to most of those IDs on the vendor's own API fail. The tool half misses
this kind of staleness because its 43 tools don't include AI models.

### What we measured

- **Skills studied:** the same 458,137 distinct skills. 11,601 (2.5%) name a Claude, OpenAI or Gemini model ID.
- **Retired:** the exact ID was shut down on or before July 9, 2026, according to the Anthropic, OpenAI and Google
  deprecation pages (89 IDs with dates and sources in `model_retirements.csv`).

### Main result [`model_staleness_summary.csv`]

| Measure                          | Skills |           Share |
| -------------------------------- | -----: | --------------: |
| Name a retired model             |  1,835 | 15.8% of 11,601 |
| Name only retired models         |    728 |  6.3% of 11,601 |
| Already retired at the last edit |    848 |    46% of 1,835 |
| Went stale after the last edit   |    987 |    54% of 1,835 |

- **Unlike tools, about half went stale.** Only 12% of skills with outdated tool versions went stale, against 54%
  here, because models are retired quickly. But most of those shutdowns were very recent: the median is **24 days**
  before the snapshot, and only 30% are older than 30 days [`model_went_stale_exposure.csv`]. So this shows how fast
  skills expire more than how long people leave them.
- **Most common** [`model_by_id.csv`]: `claude-sonnet-4-20250514` (432 skills), `gemini-3-pro-image-preview` (359)
  and `gemini-2.0-flash` (235).
- **Copied skills are worse here too** [`model_copied_vs_rest.csv`]: 21.4% of skills copied 10+ times name a retired
  model vs. 15.4% of the rest (Fisher's exact: odds ratio 1.50, p < 0.001).
- **Most mentions are real uses** [`model_instruction_estimate.csv`]: in a random sample of 60, 47 (78%, 95% CI 66%
  to 87%) use, recommend or offer the retired model. That is about 12% of skills that name a model.

### Limits of this part

- **Only exact IDs count.** "Claude 3 Opus" or `claude-3-opus` without a date is not counted, so this is a lower bound.
- **Dates are for the vendors' own APIs.** Some models stay available longer elsewhere, such as Amazon Bedrock.
- **Some Google dates are approximate.** Google's deprecations table gives "the earliest possible" shutdown date. This
  affects three Gemini 2.5 Pro previews and two image models, `gemini-3-pro-image-preview` and
  `gemini-3.1-flash-image-preview`, which Google's changelog never confirms as shut down. Without those two, the
  share is **12.6%** (1,461 of 11,601).
- **One ID still answers.** Google re-pointed `gemini-3-pro-preview` to `gemini-3.1-pro-preview` when it retired it,
  so calls to it don't fail. Without it, the share is 15.0%.
