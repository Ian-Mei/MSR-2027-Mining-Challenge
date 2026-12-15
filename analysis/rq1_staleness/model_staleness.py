"""RQ1 (staleness), model side: do skills name AI models their vendor had already shut down?

Looks for exact API model IDs ("claude-3-opus-20240229", "gemini-2.0-flash") in each skill's text and compares them
with the shutdown dates in model_retirements.csv (committed; copied from the Anthropic, OpenAI and Google
deprecation pages on 2026-12-14, only models retired by the 2026-07-09 snapshot).

- judgeable: the skill names at least one Claude, GPT / o-series / DALL-E or Gemini model ID.
- retired:   at least one of them is in model_retirements.csv. Only-retired: all of them are.
- timing:    already retired = at least one was shut down by the skill's last commit; went stale = all of its
             retired models were shut down after it.
- Undated family names ("claude-3-opus") are not on the vendors' lists and don't count as retired. Amazon Bedrock and
  Vertex AI forms ("anthropic.claude-...-v1:0", "claude-...@2024...") have their own schedules and are skipped.

Run from the repo root:  python analysis/rq1_staleness/model_staleness.py
Writes results/rq1_staleness/model_{mentions,staleness_summary,by_id,went_stale_exposure,copied_vs_rest,
instruction_estimate}.csv and model_sample.csv.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import pandas as pd  # noqa: E402
from scipy.stats import fisher_exact  # noqa: E402
from statistics import NormalDist  # noqa: E402

from gitskills.db import connect  # noqa: E402
from gitskills.paths import results_dir  # noqa: E402

OUT = results_dir("rq1_staleness")
HERE = Path(__file__).resolve().parent
RETIREMENTS = HERE / "model_retirements.csv"
LABELS = HERE / "model_labels.csv"  # labelled copy of model_sample.csv (committed)
VALID_COMMIT_FROM = pd.Timestamp("2015-01-01")  # as in tool_staleness.py
SNAPSHOT = pd.Timestamp("2026-07-09")
COPIED_MIN = 10
SAMPLE_N = 60
SEED = 520

# A whole ID: not glued to a longer name on either side. A trailing "." is sentence punctuation.
ID = re.compile(
    r"(?<![A-Za-z0-9_.@-])("
    r"claude-(?:instant-)?\d[a-z0-9.-]*|claude-(?:opus|sonnet|haiku)-\d[a-z0-9.-]*"
    r"|gpt-\d[a-z0-9.-]*|chatgpt-4o-latest|codex-mini-latest|o[134](?:-(?:mini|pro|preview)[a-z0-9.-]*|-\d{4}-\d\d-\d\d)"
    r"|(?:text|code)-(?:ada|babbage|curie|davinci|cushman)-[a-z0-9-]+|dall-e-\d"
    r"|gemini-(?:live-)?\d[a-z0-9.-]*"
    r")(?![A-Za-z0-9_@:])", re.IGNORECASE)
PREFILTER = r"(?i)claude-|gpt-|gemini-|dall-e-|codex-mini|davinci|cushman|-(ada|babbage|curie)-|\bo[134]-"


def wilson(k: int, n: int) -> tuple[float, float]:
    z = NormalDist().inv_cdf(0.975)
    p, d = k / n, 1 + z * z / n
    half = z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5
    return (p + z * z / (2 * n) - half) / d, (p + z * z / (2 * n) + half) / d


def find_mentions(skills: pd.DataFrame, retired: pd.DataFrame) -> pd.DataFrame:
    dates = retired.set_index("model_id").retired_on
    rows = []
    for s in skills.itertuples():
        first: dict[str, re.Match] = {}
        for match in ID.finditer(s.content):
            first.setdefault(match.group(1).lower().rstrip(".-"), match)
        for model, match in first.items():
            context = s.content[max(0, match.start() - 150):match.end() + 150]
            rows.append((s.repo_full_name, s.path, s.file_sha, s.last_commit_at, s.copies, model,
                         dates.get(model, pd.NaT), " ".join(context.split())))
    return pd.DataFrame(rows, columns=["repo_full_name", "path", "file_sha", "last_commit_at", "copies", "model_id",
                                       "retired_on", "context"])


def main() -> None:
    retired = pd.read_csv(RETIREMENTS, parse_dates=["retired_on"])
    con = connect()
    con.execute("SET enable_progress_bar=false")
    population = con.execute(
        "SELECT count(*) FROM artifacts WHERE history_fetched = 1 AND dedup_primary = 1").fetchone()[0]
    skills = con.execute(f"""
        WITH c AS (SELECT file_sha, count(*) AS copies FROM artifacts GROUP BY 1)
        SELECT a.repo_full_name, a.path, a.file_sha, a.content, c.copies,
               CAST(CAST(a.last_commit_at AS TIMESTAMPTZ) AT TIME ZONE 'UTC' AS TIMESTAMP) AS last_commit_at
        FROM artifacts a JOIN c USING (file_sha)
        WHERE a.history_fetched = 1 AND a.dedup_primary = 1 AND regexp_matches(a.content, '{PREFILTER}')
        ORDER BY a.repo_full_name, a.path""").df()
    m = find_mentions(skills, retired)
    m["retired"] = m.retired_on.notna()
    m.to_csv(OUT / "model_mentions.csv", index=False)

    g = m.groupby(["repo_full_name", "path"])
    s = g.agg(last_commit_at=("last_commit_at", "first"), copies=("copies", "first"), any_retired=("retired", "any"),
              all_retired=("retired", "all"), first_retired=("retired_on", "min")).reset_index()
    old = s[s.any_retired]
    dated = old[old.last_commit_at >= VALID_COMMIT_FROM]
    already = int((dated.first_retired <= dated.last_commit_at).sum())
    summary = pd.DataFrame([
        ("population (distinct skills with history)", population, None),
        ("judgeable (name a model ID)", len(s), len(s) / population),
        ("name a retired model", len(old), len(old) / len(s)),
        ("name only retired models", int(s.all_retired.sum()), s.all_retired.mean()),
        ("already retired at the last edit", already, already / len(old)),
        ("went stale after the last edit", len(dated) - already, (len(dated) - already) / len(old)),
        ("timing unknown", len(old) - len(dated), (len(old) - len(dated)) / len(old)),
    ], columns=["group", "skills", "share"])
    summary.to_csv(OUT / "model_staleness_summary.csv", index=False)
    print(summary.round(3).to_string(index=False))

    r = m[m.retired].assign(went=lambda d: d.retired_on > d.last_commit_at).merge(
        retired[["model_id", "vendor"]], on="model_id")
    by_id = r.groupby(["vendor", "model_id", "retired_on"]).agg(skills=("path", "size"), went_stale=("went", "sum"))
    by_id = by_id.sort_values("skills", ascending=False).reset_index()
    by_id.to_csv(OUT / "model_by_id.csv", index=False)
    print("\n" + by_id.head(15).to_string(index=False))
    print(r.drop_duplicates(["repo_full_name", "path", "vendor"]).vendor.value_counts().to_string())

    # How long had the went-stale skills had to catch up? (days from the first shutdown to the snapshot)
    waited = (SNAPSHOT - dated[dated.first_retired > dated.last_commit_at].first_retired).dt.days
    exposure = pd.DataFrame([("median days since shutdown", waited.median())]
                            + [(f"share shut down more than {t} days before the snapshot", (waited > t).mean())
                               for t in (30, 90)], columns=["measure", "value"])
    exposure.to_csv(OUT / "model_went_stale_exposure.csv", index=False)
    print("\nwent stale: " + exposure.round(3).to_string(index=False, header=False))

    copied = s.copies >= COPIED_MIN
    table = [[int((s.any_retired & c).sum()), int((~s.any_retired & c).sum())] for c in (copied, ~copied)]
    odds, p = fisher_exact(table)
    cmp = pd.DataFrame([(name, sum(t), t[0], t[0] / sum(t), odds, p) for name, t in zip(("copied 10+", "rest"), table)],
                       columns=["group", "judgeable", "retired", "share", "fisher_odds_ratio", "fisher_p"])
    cmp.to_csv(OUT / "model_copied_vs_rest.csv", index=False)
    print("\n" + cmp.to_string(index=False))

    sample = (m[m.retired].sort_values(["repo_full_name", "path", "retired_on", "model_id"])
              .drop_duplicates(["repo_full_name", "path"]).sample(SAMPLE_N, random_state=SEED))
    sample = sample[["repo_full_name", "path", "model_id", "context"]].assign(instructs="", reason="")
    sample.to_csv(OUT / "model_sample.csv", index=False)
    if LABELS.exists():
        labels = sample[["repo_full_name", "path", "model_id"]].merge(pd.read_csv(LABELS), how="left")
        if labels.instructs.isna().any():
            raise SystemExit("model_labels.csv doesn't cover the current sample; label model_sample.csv again")
        k, n = int(labels.instructs.sum()), len(labels)
        lo, hi = wilson(k, n)
        pd.DataFrame([(n, k, k / n, lo, hi)], columns=["labelled", "instructs", "share", "ci_low", "ci_high"]).to_csv(
            OUT / "model_instruction_estimate.csv", index=False)
        print(f"\ninstructs the agent to use the retired model: {k}/{n} = {k / n:.1%} (95% CI {lo:.1%} to {hi:.1%})")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
