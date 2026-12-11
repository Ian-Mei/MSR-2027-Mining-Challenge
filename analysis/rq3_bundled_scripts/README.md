# RQ3: Bundled scripts

**Owner:** Chloe

**Question:** How often do skills bundle executable files, and how widely are these skills copied?
Planned experiment: [project plan](../../docs/project_plan.md#experiments).

## First thing to check

Does `artifact_siblings` include the scripts' contents, or only paths and flags? Run `run.py` after downloading the
table. If contents are missing, scripts must be fetched from GitHub, which changes the plan. Tell the team and the TA.

**Never execute a script from the dataset.**

## Done when

TODO: define the criteria for calling RQ3 done. This answers the TA's mid-point question, "How will you know
when you are done?".

## Tasks

- [ ] Share of skills with bundled scripts, by extension (.sh, .py, .js, ...)
- [ ] Copy counts for skills with vs. without scripts
- [ ] Static classifier: read-only / modifies files or system / uses network (rules per language)
- [ ] Hand-check a sample of classified scripts; report agreement
- [ ] Compare copy spread across the three groups (with a statistical test, for example Mann-Whitney U)
- [ ] Top-copied skills vs. random sample, reported separately, with a statistical test
- [ ] `FINDINGS.md`: answer, numbers, charts, threats to validity

## Files

- `run.py`: starter script. Prints the `artifact_siblings` schema. Writes to `results/rq3_bundled_scripts/`.

## Outputs (in `results/rq3_bundled_scripts/`)

List every file your script writes. Which report table or figure each becomes goes in the
[root README](../../README.md#reproducing-the-results).

| File | Contents |
| --- | --- |
| TODO | |
