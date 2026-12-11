# RQ2: Risky modified copies

**Owner:** Euba

**Question:** Do modified copies of widely reused skills introduce command execution or network access absent
from the original (the analog of a supply-chain attack in an ecosystem without a registry)?
Planned experiment: [project plan](../../docs/project_plan.md#experiments).

This is the hardest RQ. Get a narrow version working first, then widen it.

## Done when

TODO: define the criteria for calling RQ2 done. This answers the TA's mid-point question, "How will you know
when you are done?".

## Tasks

- [ ] Pick the top N most-copied skills (start with N = 50) by content hash and by `name`
- [ ] Near-duplicate grouping (for example MinHash or token Jaccard); check a sample of groups by hand
- [ ] Parent = earliest first-commit date; mark groups where the order is uncertain
- [ ] Diff each modified copy against its parent; extract added lines
- [ ] Detector for added risk: shell commands, `curl`/`wget`, `| sh`, package installs, new URLs
- [ ] Hand-label a sample of flagged and unflagged diffs; report precision (and recall on the sample)
- [ ] Report with and without uncertain-parent groups; top skills vs. random sample
- [ ] Statistical test for the top-copied vs. random comparison
- [ ] `FINDINGS.md`: answer, numbers, worked examples, threats to validity

## Files

- `run.py`: starter script. Writes to `results/rq2_modified_copies/`.

## Outputs (in `results/rq2_modified_copies/`)

List every file your script writes. Which report table or figure each becomes goes in the
[root README](../../README.md#reproducing-the-results).

| File | Contents |
| --- | --- |
| TODO | |
