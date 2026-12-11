# Analysis workspaces

One folder per research question. Each owner works in their own folder, so nobody edits the same files.

| Folder | RQ | Owner(s) |
| --- | --- | --- |
| [rq1_staleness/](rq1_staleness/) | How often do skills become outdated? | Ian, Ethan |
| [rq2_modified_copies/](rq2_modified_copies/) | Do modified copies add command execution or network access? | Euba |
| [rq3_bundled_scripts/](rq3_bundled_scripts/) | How often do skills bundle executables, and how far do they spread? | Chloe |

## Rules

- **Your folder is yours.** Put scripts, notebooks and notes for your RQ there.
- **Shared code goes in `src/gitskills/`** (for example, commit-date helpers that both RQ1 and RQ2 use).
  Tell the team in chat before you change a shared function.
- **Outputs go in `results/<rq folder>/`**, which git ignores. Every table or chart must be reproducible by
  running a script in your folder.
- **Clear notebook outputs before committing.**
- **Never run a script from the dataset.** Static analysis only (see risks in [docs/project_plan.md](../docs/project_plan.md)).
- Work on a branch named after your RQ (for example `rq2`), and open a PR into `main` when something works.
  Everything in the report must end up on `main`: the graders check the replication package.
- **Replication package rule:** every number, table and figure in the report must come from your `run.py` (or a
  script next to it). List each file it writes in your folder's README under "Outputs", and add each report table
  or figure to the reproduction table in the [root README](../README.md#reproducing-the-results). Copy final
  figures into `paper/figures/`.

## Final submission

Requirements, RQ status and the checklist for the report, slides and replication package: [docs/final_submission.md](../docs/final_submission.md).
