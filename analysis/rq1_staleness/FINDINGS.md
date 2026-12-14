# RQ1 Findings: Staleness

**Question:** How often do skills become outdated relative to the projects and tools they describe?

This file covers the **tool staleness** half (Ethan). The repo staleness half (Ian) can be added as its own section.

Every number below comes from `python analysis/rq1_staleness/tool_staleness.py` (files in `results/rq1_staleness/`).
The file each number comes from is given in brackets.

## Tool staleness

### The short answer

About **1 in 3** skills that name a specific version of a tool name a version that is **no longer supported**
(past its end-of-life date). Not every mention is an instruction, though. Some are just examples or history.
When we count only skills that actually tell the agent to use the old version, it is about **1 in 5**.

Most of these skills were **already out of date when they were written** (88%). Only a small share (12%) were fine
when written and then went out of date because nobody updated them. Skills that are copied a lot (10 or more
copies) are **more likely to be out of date** than other skills.

### What we measured

- **Skills studied:** 458,137 distinct skills with commit history. 17,615 of them mention a specific version of
  one of the 43 tools we track (Python, Node.js, Next.js, Go, Ubuntu, and so on). 12,688 of those mention a tool
  that has end-of-life dates, so we can judge whether they are out of date. These 12,688 are our data points.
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

- **Born stale: 3,647 (88%).** The version was already unsupported on the day of the skill's last edit. The author
  wrote in an old version from the start, likely copied from older docs, tutorials or model training data.
- **Went stale: 491 (12%).** The version was still supported at the last edit, then lost support and the skill was
  never updated. This is the "nobody maintained it" case.
- 5 could not be placed (unknown timing).

Went stale is small partly because most skills are only a few months old, so there has been little time for
versions to expire after they were written.

### Which tools [`tool_staleness_summary.csv`]

Node.js is the biggest source: 1,282 of the 2,166 skills that name a Node version name an unsupported one (59%),
usually Node 18 or 20. Python is much better: only 200 of 2,306 (8.7%). Next.js sits in the middle at 479 of
2,165 (22%).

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

### For the results slide

RQ1 gets one slide, shared with the repo half, and about 70 seconds (3:30 for three RQ slides). The tool half
should fit in about half of that.

- **Headline number:** about 1 in 3 skills that name a tool version name an unsupported one (32.7%). It drops to
  27.3% when we ignore old versions mentioned next to a newer one, and to about 21% when we count only skills that
  tell the agent to use it. 88% were already outdated when written.
- **Chart:** `tool_lag_hist.png` (how many years behind each mentioned version is, split by past end-of-life,
  supported, and no end-of-life data).
- **How we know it makes sense:** 97% of 200 hand-checked mentions were the right tool and version, and the
  "instructs" number comes from reading 100 stale skills by hand.
