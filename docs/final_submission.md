# Final submission

Requirements and our checklist for the final project, in one place. Official source:
[finalProject.pdf](https://people.cs.umass.edu/~brun/class/2026Fall/CS520/project/finalProject.pdf). Challenge
description: <https://2027.msrconf.org/track/msr-2027-mining-challenge>. Canvas:
<https://umamherst.instructure.com/courses/41134>. Check items off as they finish.

## Deadlines and deliverables

| What | When |
| --- | --- |
| Final presentation: 7-min talk at a group meeting with our TA (book a slot early; be ready by Thu Dec 10) | Thu Dec 10 - Tue Dec 15, 2026 |
| Canvas submission (one member submits) | **Tue Dec 15, 2026, 11:55 PM EST** |

The final project has four parts: (1) the presentation, (2) the report, (3) the replication package, and (4) the
contributions statement, which is an appendix of the report. On Canvas we submit three items:

- [ ] Report PDF, including the contributions statement appendix
- [ ] Link to the replication package repository
- [ ] Slides PDF

## Remaining, in order (as of Dec 14)

1. Before 2:30 PM Dec 15: finish the slides (Problem, Design, RQ2, RQ3, Conclusions), assign speakers, rehearse
   under 7 minutes. Everyone attends.
2. Merge every RQ branch into `main` (`rq1-tool` is already merged into `rq1`).
3. Write `main.tex`: most sections are still TODO, including authors' full names and the contributions appendix.
4. Replication package: README reproduction table, `requirements-lock.txt`, disk, RAM and runtime, a fresh-clone
   check, and a public repo.
5. By 11:55 PM Dec 15, one member submits to Canvas: the report PDF, the repo link and the slides PDF.

## Grading (100 points)

No points are lost for negative results, as long as they are reported honestly and explained.

| Criterion | Points | What graders check |
| --- | --- | --- |
| Presentation | 10 | Within 7 min (stopped at 8, no credit for parts not reached), clear slides, practiced, focused on results, more than one member can answer questions |
| Format and clarity | 10 | 11 pt main text, 1-inch margins, letter paper, at most 10 pages excluding references and appendices; clear writing; legible, labeled figures and tables; states findings, not only what was done |
| Introduction and related work | 10 | Problem, why it matters, RQs, summary of answers; related work cites published papers and relates them to our work |
| Methodology | 15 | Data, pipeline and design per RQ, repeatable. MSR: dataset named; selection, filtering, and number of data points per analysis |
| Results | 25 | Every RQ answered, statistical tests where relevant, results make sense, scope fits team size. MSR: RQs relate to the challenge description |
| Discussion, threats, conclusion | 10 | Meaning of results, credible threats and mitigations, future work |
| Replication package | 15 | Accessible repo; README covers install, data, and reproducing every table and figure; code plausibly produces the results |
| Slides and contributions | 5 | Slides on Canvas; specific contributions per member |

## Where each RQ stands

The only place RQ status is tracked. Tasks and "Done when" criteria are in each RQ's README under
[analysis/](../analysis/).

| RQ | Owner(s) | In the repo now | Missing for the report |
| --- | --- | --- | --- |
| RQ1 repo staleness | Ian | `analysis/rq1_staleness/run.py` on branch `rq1` (not merged to `main`): gap between skill last commit and repo `pushed_at`, stale shares at 3/6/12 months by location class, age-conditioned rates, histogram; repo section of `FINDINGS.md` | Copied vs. rest test; RQ1 repo prose in the report; merge to `main` |
| RQ1 tool staleness | Ethan | `analysis/rq1_staleness/tool_staleness.py`, merged into `rq1` (not yet into `main`): versioned tool extraction for 43 endoflife.date tools, cached EOL data (`eol_cache.json`), EOL stale rate (born vs. went stale) with the newest-version rule, technical lag, majors behind, copied vs. rest tests (Fisher's exact, Mann-Whitney U), hand-labelled precision (97%, n = 200) and instruction samples (n = 100), all-skills robustness check (chi-square), `FINDINGS.md`, figure and table skeleton in `paper/` | RQ1 tool prose in the report; merge to `main` |
| RQ1 outdated copies and retired AI models | Ian | `copy_lag.py` and `model_staleness.py` in `analysis/rq1_staleness/`, with committed source data and sections in `FINDINGS.md` (on branch `rq1`) | Check the 60 labels in `model_labels.csv`; report prose; merge to `main` |
| RQ2 modified copies | Euba | Starter script only (check for unpushed work) | Grouping, parent choice, diff detector, precision sample, results |
| RQ3 bundled scripts | Chloe | Starter script only (check for unpushed work) | Extension counts, static classifier, agreement check, Mann-Whitney U test, results |

## Presentation (7 min hard limit)

All members attend; missing it without a valid excuse costs that student 20 of 100 points. Results get most of the
time. Each speaker should also be ready for questions on another member's part. Use the TA's feedback to improve the
report before it is due.

| Slide(s) | Required topic | Content | Time | Speaker |
| --- | --- | --- | --- | --- |
| 1 | The Problem | GitSkills, the three RQs, one-sentence summary on the slide | 1:00 | TBD |
| 2 | The Design | Data, filtering (`history_fetched = 1`, samples), pipeline per RQ, what we measured | 1:30 | TBD |
| 3-5 | The Results | One slide per RQ: key number or chart, and how we know it makes sense | 3:30 | RQ owners |
| 6 | The Conclusions | What it means, main threats to validity, what we learned | 1:00 | TBD |

- [x] Slot booked with TA: Tue Dec 15, 2:30 PM
- [ ] Slides drafted, in the [Google Slides deck](https://docs.google.com/presentation/d/1qwQKbSGw52A_absC_kLGqT548GP2phgpC5HRyDN17yU/edit): RQ1 design, results and backup slides done; Problem, RQ2, RQ3 and Conclusions slides still to do
- [ ] Speakers assigned in the table above
- [ ] Rehearsed under 7 minutes
- [ ] Slides exported to PDF for Canvas

## Report ([paper/main.tex](../paper/main.tex))

Format: main text 11 pt, 1-inch margins, letter paper, at most 10 pages not counting references and appendices.
Figures, tables, captions, footnotes and references may be smaller. Staff may skip appendices other than the
contributions statement, so everything needed goes in the 10 pages.

The paper is split into one file per section under `paper/sections/` so we can write in parallel without merge
conflicts. Edit only the files you own; `paper/main.tex` is locked (ask Ethan). In `related.tex` and
`discussion.tex`, each RQ owner writes only between their RQ's marker comments. Put citations in your own
`paper/refs_*.bib`. Prefix labels with the RQ (`tab:rq2-...`). Claim a TBD row in the team chat.

| Section | File(s) in `paper/sections/` | Pages | What it must contain | Owner | Status |
| --- | --- | --- | --- | --- | --- |
| Abstract + Introduction | `abstract.tex`, `intro.tex` | 1.0 | Problem, why it matters, RQs stated explicitly, summary of the answers (readable on its own) | Ethan | Drafted |
| Background and related work | `related.tex` (+ one paragraph per RQ owner) | 1.0 | Published research papers, and how our work relates to each | Ethan + RQ owners | Opening, RQ1 and RQ2 drafted; RQ3 paragraph missing |
| Methodology: dataset | `data.tex` | 0.75 | GitSkills, how we selected, filtered and processed it, data points per analysis, how RQs relate to the challenge | Ethan | Drafted (Table `tab:data-points`) |
| RQ1 repo staleness | `rq1_repo_method.tex`, `rq1_repo_results.tex` | about 1.1 | Repeatable design; what we found, with tables, figures and tests | Ian | Drafted in the paper (method, results, Tables `tab:rq1-repo` and `tab:rq1-copies`, related-work and threats paragraphs); needs a page-length check once built |
| RQ1 tool staleness | `rq1_tool_method.tex`, `rq1_tool_results.tex` | about 1.1 | Same | Ethan | Notes, table and figure in place; prose to write |
| RQ2 modified copies | `rq2_method.tex`, `rq2_results.tex` | 1.75 | Same | Euba | Not started |
| RQ3 bundled scripts | `rq3_method.tex`, `rq3_results.tex` | 1.75 | Same | Chloe | Not started |
| Discussion and threats to validity | `discussion.tex` (+ one threats paragraph per RQ owner) | 1.0 | What results mean; data bias, measurement error, confounders, sample size; mitigations | Ethan + RQ owners | Opening, shared, RQ1 and RQ2 threats drafted; RQ3 threats missing |
| Conclusion | `conclusion.tex` | 0.25 | Contributions, findings, future work | Ethan | Drafted |
| Appendix: contributions statement | `contributions.tex` (each edits own bullet) | - | Per member, specific bullets (e.g. "wrote the RQ1 scripts and produced Table 2"); all members agree, or contact the professor before the deadline | Everyone | Not started |

Order: RQ sections, related work, dataset and the intro framing can all start now. Each RQ results file ends with
an "RQn answer:" sentence; the intro answer summary, abstract, discussion and conclusion are written from those
once they land.

- [ ] At least 2 published papers per RQ in related work (owners pick)
- [ ] Every RQ states the number of data points it is based on
- [ ] Statistical test for every comparison (top-copied vs. random, group comparisons)
- [ ] Each RQ meets its "Done when" criteria (in its README), which answers the TA's mid-point question
- [ ] Full names of all authors in `main.tex`
- [ ] Builds to PDF with 11 pt main text, 1-inch margins, letter paper; main text at most 10 pages
- [ ] Every table and figure is listed in the README's reproduction table

## Replication package (this repo)

- [ ] All RQ branches merged into `main`
- [ ] Each RQ's `run.py` produces every number, table and figure it contributes to the report
- [ ] README reproduction table filled in (report item, script, output file)
- [ ] Dependency versions pinned: `pip freeze > requirements-lock.txt` from the environment that produced the results
- [ ] README states disk, RAM and runtime needed
- [ ] Fresh-clone check: clone, install, download data, run each script
- [ ] Course staff can access the repo (make it public or add the TA). It lives at `github.com/Ian-Mei/MSR-2027-Mining-Challenge`, so Ian controls this
- [ ] No notebook outputs or data files committed
