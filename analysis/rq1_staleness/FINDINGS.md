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

- **Against their own repo:** most skills are young, so few look stale yet (12.4% at 3 months). Among skills old
  enough to tell, about **1 in 3 is left behind by its repo within 3 months**, and about 1 in 6 within 6 months.
- **Against the tools they name:** about **1 in 5** skills that name a specific tool version tell the agent to use
  one that is no longer supported. Few skills name an exact version at all (3.8%), so that is about 0.6% of all
  skills. Of the skills that mention an unsupported version, **88%** did so when it was already unsupported at their
  last edit.
- **Against the source they were copied from:** **59%** of exact copies of skills from four popular repos are a
  version the source had already replaced (37% if we only count versions replaced more than 30 days earlier).
- **Against the AI models they name:** **16%** of skills that name a model ID name one that has been shut down.
- **Copying:** heavily copied skills are more often stale on tools (41% vs. 32%, p < 0.001) and on AI models (21% vs.
  15%, p < 0.001).

## Repo staleness

### The short answer

Measured against their own repo, skills are usually kept up to date over short spans: the median gap between a
skill's last edit and the repo's last push is about **16 days**. But the ecosystem is very young, and that hides
the problem. Among skills old enough to tell, **35%** were left behind by their repo for more than 3 months, and
**17.5%** for more than 6 months.

### What we measured

- **Skills studied:** 458,473 skills with commit history (`history_fetched = 1`), in 113,824 repos. These are
  our data points.
- **Gap:** the repo's last push (`repos.pushed_at`) minus the skill's last commit (`artifacts.last_commit_at`),
  in days. A negative gap (skill edited after the recorded push) counts as 0.
- **Stale at T months:** the repo kept being pushed to for more than T months after the skill last changed.
  We report T = 3, 6 and 12.

### Main result, by where the skill lives [`repo_staleness_summary.csv`]

| Location class | Skills | Repos | Median gap (days) | 75th percentile (days) | Stale 3 mo | Stale 6 mo | Stale 12 mo |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| canonical | 272,686 | 58,554 | 15.1 | 51.0 | 11.8% | 0.70% | 0.012% |
| skills-dir | 121,175 | 46,147 | 14.5 | 55.7 | 13.3% | 0.16% | 0.006% |
| other | 64,612 | 14,981 | 26.2 | 55.8 | 13.0% | 0.21% | 0.034% |
| **All** | **458,473** | **113,824** | **15.8** | **53.1** | **12.4%** | **0.49%** | **0.014%** |

Where the skill lives makes little difference: the three location classes behave alike.

### Most skills are too young to judge [`repo_staleness_age_conditioned.csv`]

A skill written two months before the snapshot cannot be 6 months stale yet, so the raw rates above understate
staleness. Counting only skills last edited at least T months before the snapshot (July 9, 2026):

| Threshold | Skills old enough | Stale share |
| --- | ---: | ---: |
| 3 months | 154,133 | **35.0%** |
| 6 months | 11,435 | **17.5%** |
| 12 months | 106 | 58.5% (too few skills to rely on) |

**Figure:** `repo_gap_hist.png` shows the gap in months on a log scale, with lines at 3, 6 and 12 months.

### Limits of this half (threats to validity)

- **`pushed_at` counts pushes to any branch,** so a repo can look more active than its default branch is, which
  overstates staleness.
- **A repo that moved on is not proof the skill is wrong.** The repo may have changed code the skill doesn't
  describe. The gap shows a skill was left untouched while its repo kept changing, not that its content is wrong.
- **Abandoned repos.** If a whole repo stops, its skills stop with it and the gap stays small, so this measure
  does not count abandonment as staleness.
- **Most skills are young.** The 12-month rate rests on only 106 skills.
- **No copied vs. rest test yet** for this half (the tool half has one).

## Tool staleness

### The short answer

About **1 in 3** skills that name a specific version of a tool name a version that is **no longer supported**
(past its end-of-life date). Not every mention is an instruction, though. Some are just examples or history.
When we count only skills that actually tell the agent to use the old version, it is about **1 in 5**.

Most of the skills that mention an unsupported version were **already out of date at their last edit** (88%). Only a
small share (12%) were fine at their last edit and went out of date afterwards. Skills that are copied a lot (10 or more
copies) are **more likely to be out of date** than other skills.

### What we measured

- **Skills studied:** 458,137 distinct skills with commit history. 17,615 of them mention a specific version of
  one of the 43 tools we track (Python, Node.js, Next.js, Go, Ubuntu, and so on). 12,688 of those mention a tool
  that has end-of-life dates, so we can judge whether they are out of date. These 12,688 are our data points.
- **This is a small part of all skills:** only 3.8% (17,615) name an exact tool version, so the 21% below works out to
  about 0.6% of all skills.
- **Out of date ("stale"):** the skill names a version whose support had ended by the snapshot date
  (July 9, 2026). End-of-life dates come from endoflife.date and are saved in `eol_cache.json`.
- **We only count exact versions** in the main result ("Node 18", `python:3.9`). Mentions like "Node 18+" or
  "requires Python 3.8 or later" are minimums, not exact versions, and are reported separately.

### Main result: how many skills are stale [`tool_staleness_summary.csv`, `tool_instruction_estimate.csv`]

We report the result three ways, from loosest to strictest:

| Measure | What counts | Stale skills | Share of 12,688 |
| --- | --- | --- | --- |
| Any mention | Any old version anywhere in the skill | 4,143 | **32.7%** |
| Newest version | Only if the skill names no newer version of the same tool | 3,459 | **27.3%** |
| Instructs | Only if the skill tells the agent to use the old version (estimated from a hand-checked sample) | about 2,667 (95% CI 2,262 to 3,072) | **21.0%** (95% CI 17.8% to 24.2%) |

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
2,165 (22%). Go is the worst by share (250 of 288, 87%), Ubuntu is at 27% (224 of 819), and PostgreSQL is the best
of the large ones (34 of 1,497, 2.3%).

Node.js also explains most of the skills that went stale: 379 of the 491.

### How far behind: technical lag [`tool_mentions.csv`, `tool_lag_hist.png`]

Technical lag is the number of days between the release of the version a skill names and the newest release of
that tool at the snapshot.

- Across all 25,150 exact mentions, the **median lag is 672 days** (about 1.8 years).
- 59% of mentions are at least 1 year behind, and 17% are at least 3 years behind.
- For mentions that are past end-of-life, the median lag is 1,113 days (about 3 years).

**Figure:** `tool_lag_hist.png` shows the lag in years, with each bar split into past end-of-life, still
supported, and no end-of-life data.

### Copied skills vs. the rest [`tool_copied_vs_rest.csv`]

We compared skills copied 10 or more times (808 judgeable) with all other skills (11,880 judgeable).

| Measure | Copied 10+ | Rest | Test |
| --- | --- | --- | --- |
| Stale, any mention | 41.0% | 32.1% | Fisher's exact: odds ratio 1.47, p < 0.001 |
| Stale, newest version | 32.5% | 26.9% | Fisher's exact: odds ratio 1.31, p < 0.001 |
| Median lag of the most outdated mention per skill | 742 days | 728 days | Mann-Whitney U: p < 0.001 |

Copied skills are clearly more likely to be stale. The lag difference is statistically significant but small in
practice (2 weeks).

### Is the extraction right? Precision [`tool_precision.csv`]

We checked 200 random mentions by hand to see whether each was really the tool and version we said it was.

- **97% correct overall** (200 checked).
- Exact mentions: 95.2% (125 checked). Minimum mentions: 100% (75 checked).

### Robustness check: all skills [`tool_staleness_all_skills.csv`]

The main result only uses skills with commit history (needed for born vs. went). To check that this choice does
not change the picture, we also ran the stale rate on all 1,877,981 distinct skills.

- With history: 32.7% stale. Without history: 38.6% stale. All skills together: 37.0%.
- The difference is statistically significant (chi-square, p < 0.001), and skills without history are a bit
  more often stale. So our main number, if anything, **understates** staleness.

### Limits of this study (threats to validity)

- **One person labelled the samples.** The precision and "instructs" labels were done by one person, with no second
  labeller to check agreement.
- **The newest-version rule can miss real targets.** If a skill supports several versions on purpose ("must still
  work on Python 3.9", "Laravel 11 or 12"), the rule treats the older one as history and does not count it.
- **Bare major versions understate lag.** "Rails 8" is mapped to the newest Rails 8 release, so its lag is as small as
  it can be.
- **Some tools have no end-of-life dates.** React, Vue 3, Tailwind and a few others have no end-of-life data on
  endoflife.date, so they are left out of the stale share (they still count for lag).
- **Most skills are young.** Many skills are only a few months old, so "went stale" has had little time to happen.
  The 12% will likely grow over time.
- **Some edits are after the snapshot.** The crawl ran until July 20, 2026, so a few skills were last edited after
  the July 9 snapshot. These are counted as born stale.
- **Only 43 tools.** Tools not on endoflife.date, and skills that name no version at all, are not measured.
- **Staleness without a version number is missed.** Retired AI models are covered in their own part below, but things
  like `actions/checkout@v2` are not, so tool staleness is a lower bound.
- **End-of-life dates can change.** They were saved from endoflife.date on December 13 and 14, 2026; fetching them again
  may change the results slightly.
- **"The rest" is not a random sample.** We compare copied skills with all other skills, and the copied group is small
  (808 judgeable skills).

### For the results slide

RQ1 gets one slide, shared with the repo half, and about 70 seconds (3:30 for three RQ slides). The tool half
should fit in about half of that.

- **Headline number:** about 1 in 3 skills that name a tool version name an unsupported one (32.7%). It drops to
  27.3% when we ignore old versions mentioned next to a newer one, and to about 21% when we count only skills that
  tell the agent to use it. 88% of the 4,143 that mention one were already outdated at their last edit.
- **Chart:** `tool_lag_hist.png` (how many years behind each mentioned version is, split by past end-of-life,
  supported, and no end-of-life data).
- **How we know it makes sense:** 97% of 200 hand-checked mentions were the right tool and version, and the
  "instructs" number comes from reading 100 stale skills by hand.

## Outdated copies of popular skills

### The short answer

We took four popular source repos and checked copies of their skills in other repos. Of the exact copies we could
judge, **59%** are an older version that the source had already replaced by the snapshot. The typical outdated copy
is **2 versions and 66 days behind**. Nothing tells the repo that copied a skill that a newer version exists.

### What we measured

- **Sources:** `anthropics/skills`, `obra/superpowers`, `vercel-labs/agent-skills` and
  `nextlevelbuilder/ui-ux-pro-max-skill`. From their git history we listed every version of every `SKILL.md`
  (389 versions, `upstream_versions.csv`).
- **Copies:** GitSkills stores each file's git hash, so a copy can be matched byte for byte to one source version.
- **Data points:** 28,776 (repo, skill) pairs in 7,273 repos. Several copies of a skill in one repo count once, and
  the pair is current if any of them is. 304 more pairs, whose skill the source has since removed, are left out.

### Main result [`copy_lag_summary.csv`]

| Source | Judged pairs | Outdated | Median versions behind | Median days behind |
| --- | ---: | ---: | ---: | ---: |
| anthropics/skills | 11,827 | 37.6% | 1 | 156 |
| obra/superpowers | 11,429 | 80.2% | 3 | 23 |
| vercel-labs/agent-skills | 3,017 | 45.1% | 7.5 | 129 |
| nextlevelbuilder/ui-ux-pro-max-skill | 2,503 | 76.8% | 3 | 18 |
| **All** | **28,776** | **58.7%** | **2** | **66** |

- **The most copied file in the dataset is an outdated one:** the old Anthropic `pdf` skill, with 1,409 copies,
  replaced on February 4, 2026.
- **Active repos have outdated copies too** [`copy_lag_by_repo_activity.csv`]: 32% of outdated copies are in repos
  that were still being pushed to more than 30 days after the source replaced that version.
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
already shut down by the snapshot. Calls to those IDs on the vendor's own API fail. This is a kind of staleness the
tool half misses, because endoflife.date does not track these models.

### What we measured

- **Skills studied:** the same 458,137 distinct skills. 11,601 (2.5%) name a Claude, OpenAI or Gemini model ID.
- **Retired:** the exact ID was shut down on or before July 9, 2026, according to the Anthropic, OpenAI and Google
  deprecation pages (89 IDs with dates and sources in `model_retirements.csv`).

### Main result [`model_staleness_summary.csv`]

| Measure | Skills | Share |
| --- | ---: | ---: |
| Name a retired model | 1,835 | 15.8% of 11,601 |
| Name only retired models | 728 | 6.3% of 11,601 |
| Already retired at the last edit | 848 | 46% of 1,835 |
| Went stale after the last edit | 987 | 54% of 1,835 |

- **Unlike tools, about half went stale.** Only 12% of skills with outdated tool versions went stale, against 54%
  here, because models are retired quickly. But most of those shutdowns were very recent: the median is **24 days**
  before the snapshot, and only 31% are older than 30 days [`model_went_stale_exposure.csv`]. So this shows how fast
  skills expire more than how long people leave them.
- **Most common** [`model_by_id.csv`]: `claude-sonnet-4-20250514` (432 skills), `gemini-3-pro-image-preview` (359)
  and `gemini-2.0-flash` (235).
- **Copied skills are worse here too** [`model_copied_vs_rest.csv`]: 21.4% of skills copied 10+ times name a retired
  model vs. 15.4% of the rest (Fisher's exact: odds ratio 1.50, p < 0.001).
- **Most mentions are real uses** [`model_instruction_estimate.csv`]: in a random sample of 60, 47 (78%, 95% CI 66%
  to 87%) use, recommend or offer the retired model. That is about 12% of skills that name a model. **These labels
  are a first pass made by Claude; a team member still has to check them (`model_labels.csv`).**

### Limits of this part

- **Only exact IDs count.** "Claude 3 Opus" or `claude-3-opus` without a date is not counted, so this is a lower bound.
- **Dates are for the vendors' own APIs.** Some models stay available longer elsewhere, such as Amazon Bedrock.
- **Some Google dates are approximate.** For three Gemini 2.5 Pro previews, the page gives the earliest possible date.
