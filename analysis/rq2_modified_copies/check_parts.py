"""Are the downloaded parts ordered by repo/date, or mixed? Static metadata only."""
import duckdb
from pathlib import Path
root = Path(__file__).resolve().parents[2] / "data" / "gitskills" / "data" / "artifacts"
con = duckdb.connect()
src = f"read_parquet('{root.as_posix()}/*.parquet', filename='src_file')"
print(con.sql(rf"""SELECT regexp_extract(src_file, 'part-(\d+)', 1) AS part, count(*) AS n_rows,
    count(DISTINCT repo_full_name) AS repos, min(repo_full_name) AS min_repo, max(repo_full_name) AS max_repo,
    min(discovered_at) AS min_disc, max(discovered_at) AS max_disc,
    round(avg(dedup_primary), 2) AS primary_frac, round(avg(history_fetched), 2) AS history_frac
    FROM {src} GROUP BY 1 ORDER BY 1""").df().to_string(index=False))
print(con.sql(rf"""WITH r AS (SELECT repo_full_name, count(DISTINCT regexp_extract(src_file, 'part-(\d+)', 1)) AS np
    FROM {src} GROUP BY 1) SELECT count(*) AS repos, sum((np > 1)::INT) AS repos_in_multiple_parts FROM r""").df().to_string(index=False))