"""RQ1 (staleness), tool side: do skills mention tool versions that are past end of life (EOL)?

For each skill with fetched history, extract versioned mentions of popular tools (e.g. "Python 3.8", `node:20`,
"Django 4.2") and look up each version's release and EOL dates on endoflife.date. Measures:

- primary:   stale = the mentioned version was past EOL at the snapshot (2026-07-09). Exact versions are the
             main result; minimums ("Python 3.8+", ">= 18", "3.8-3.11", "or later") are reported separately.
- newest:    the same, but a stale mention only counts if the skill names no newer version of that tool (older
             versions next to newer ones are mostly migrations, warnings and comparisons, not instructions).
- validation: a stratified sample of stale skills to hand-label for "instructs the agent to use an EOL version",
             giving an estimated share with a 95% CI once labelled.
- timing:    born stale (already EOL at the skill's last commit) vs. went stale (reached EOL after it).
- secondary: technical lag in days (newest release at the snapshot minus the mentioned version's release).
- backup:    majors behind (newer major versions released by the snapshot).
- comparison: skills copied 10+ times (same file_sha) vs. all other skills (Fisher's exact, Mann-Whitney U).

EOL data is cached in analysis/rq1_staleness/eol_cache.json (committed). It is fetched only when missing or
with --refresh-eol.

- robustness: with --all-skills, only the stale rate on all distinct skills (no history needed), with history vs.
             without history (chi-square). Writes tool_staleness_all_skills.csv and nothing else.

Run from the repo root:  python analysis/rq1_staleness/tool_staleness.py [--refresh-eol] [--all-skills]
Writes results/rq1_staleness/tool_*.csv, precision_sample.csv and tool_lag_hist.png.
"""

import argparse
import json
import math
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import chi2_contingency, fisher_exact, mannwhitneyu  # noqa: E402

from gitskills.db import connect  # noqa: E402
from gitskills.paths import results_dir  # noqa: E402

OUT = results_dir("rq1_staleness")
HERE = Path(__file__).resolve().parent
EOL_CACHE = HERE / "eol_cache.json"
PRECISION_LABELS = HERE / "precision_labels.csv"  # hand-labelled copy of precision_sample.csv (committed)
SNAPSHOT = date(2026, 7, 9)  # GitSkills discovered_at date
VALID_COMMIT_FROM = date(2015, 1, 1)  # earlier last_commit_at values are bogus (e.g. 2000-01-01)
# last_commit_at after SNAPSHOT is real (the crawl ran until 2026-07-20); such stale skills count as born stale.
COPIED_MIN = 10  # "copied" = same content (file_sha) at least this many times in the dataset
PRECISION_N = 200
INSTRUCTION_LABELS = HERE / "instruction_labels.csv"  # hand-labelled copy of instruction_sample.csv (committed)
INSTRUCTION_N = {"A": 60, "B": 40}  # stale skills to label per stratum (see instruction_sample)
SEED = 520

# tool -> (endoflife.date product, regexes). Each regex has one capture group: the version.
# Regexes run in DuckDB (RE2) and again in Python `re`, so stick to syntax both support.
TOOLS = {
    "python": ("python", [r"\bpython\s?v?(3\.\d{1,2})\b", r"\bpython:(3\.\d{1,2})"]),
    "node": ("nodejs", [r"\bnode(?:\.?js)?\s?(?:v|version\s)?(1\d|2\d|30)(?:\.x|\.\d+)?\b", r"\bnode:(1\d|2\d|30)\b"]),
    "django": ("django", [r"\bdjango\s?(?:==|>=|~=|v)?\s?(\d\.\d)\b"]),
    "react": ("react", [r"\breact(?:\.js)?(?:@|\s)v?\^?(1[5-9]|2\d)\b"]),
    "nextjs": ("nextjs", [r"\b(?:next(?:\.js|js)\s?v?|next@\^?)(9|1\d)\b"]),
    "angular": ("angular", [r"\bangular(?:@|\s)v?\^?(1\d|2\d)\b"]),
    "vue": ("vue", [r"\bvue(?:\.js)?(?:@|\s)v?\^?([23])(?:\.\d+)?\b"]),
    "java": ("eclipse-temurin", [r"\b(?:java|jdk)\s?(8|11|1[7-9]|2\d)\b"]),
    "go": ("go", [r"\bgo\s?(1\.\d{2})\b"]),
    "ruby": ("ruby", [r"\bruby\s?(\d\.\d)\b"]),
    "php": ("php", [r"\bphp\s?(\d\.\d)\b"]),
    "postgres": ("postgresql", [r"\bpostgres(?:ql)?(?:\s|:)v?(1\d|9\.\d)\b"]),
    "ubuntu": ("ubuntu", [r"\bubuntu[\s:-]?(\d{2}\.04)\b"]),
    "kubernetes": ("kubernetes", [r"\bkubernetes\s?v?(1\.\d{2})\b"]),
    "dotnet": ("dotnet", [r"(?:\.net|dotnet)\s?(?:core\s)?([5-9]|10)(?:\.0)?\b"]),
    "spring-boot": ("spring-boot", [r"spring\s?boot\s?(\d\.\d)\b"]),
    "laravel": ("laravel", [r"\blaravel\s?(\d{1,2})\b"]),
    "rails": ("rails", [r"\brails\s?(\d\.\d|\d)\b"]),
    # Added 2026-12-14: the 25 next most mentioned tools on endoflife.date. Notes on version capture:
    # - "@" / "@^" forms are npm specifiers ("tailwindcss@3"); a bare major maps to the newest cycle in it.
    # - Tailwind: major only, since "Tailwind 4.0" usually means v4 and minor cycles reach EOL within months.
    # - MongoDB: major.minor only, since a bare major's newest cycle is a short-lived rapid release (7.3, not 7.0).
    # - Elasticsearch: cycles are 9.x / 8.16+ / 7 / 6, so 6 and 7 are captured as a major.
    # - NumPy: no "<" before the version ("numpy<2.0" is an upper bound).
    "tailwind": ("tailwind-css", [r"\btailwind(?:\s?css)?(?:@\^?|\s?v?)([1-4])\b"]),
    "ios": ("ios", [r"\bios\s?(1[1-9]|2[0-7])\b"]),
    "debian": ("debian", [r"\bdebian[\s:-]?v?(1[0-3]|[7-9])\b"]),
    "redis": ("redis", [r"\bredis[\s:-]?v?([5-8]\.\d{1,2}|[5-8])\b"]),
    "svelte": ("svelte", [r"\bsvelte(?:@\^?|\s?v?)([2-5])\b"]),
    "nuxt": ("nuxt", [r"\bnuxt(?:\.js|js)?(?:@\^?|\s?v?)([1-4])\b"]),
    "android": ("android", [r"\bandroid\s?v?(1[0-7]|[4-9]\.\d|[4-9])\b"]),
    "bootstrap": ("bootstrap", [r"\bbootstrap(?:@\^?|\s?v?)([2-5])\b"]),
    "express": ("express", [r"\bexpress(?:\.js|js)?(?:@\^?|\s?v?)([2-5])\b"]),
    "mysql": ("mysql", [r"\bmysql[\s:-]?v?([5-9]\.\d|[89])\b"]),
    "rust": ("rust", [r"\brust[\s:]?v?(1\.\d{2,3})\b"]),
    "alpine": ("alpine-linux", [r"\balpine(?:\s?linux)?[\s:-]?v?(3\.\d{1,2})\b"]),
    "eslint": ("eslint", [r"\beslint(?:@\^?|\s?v?)(10|[1-9])\b"]),
    "kotlin": ("kotlin", [r"\bkotlin\s?v?([12]\.\d{1,2})\b"]),
    "centos": ("centos", [r"\bcentos[\s:-]?v?([5-8])\b"]),
    "terraform": ("terraform", [r"\bterraform\s?v?(1\.\d{1,2})\b"]),
    "numpy": ("numpy", [r"\bnumpy\s?(?:==|>=|~=|v)?\s?([12]\.\d{1,2})\b"]),
    "symfony": ("symfony", [r"\bsymfony\s?v?([2-8]\.\d|[2-8])\b"]),
    "nginx": ("nginx", [r"\bnginx[\s:/-]?v?(1\.\d{1,2})\b"]),
    "dotnet-framework": ("dotnetfx", [r"\.net\s?framework\s?v?(4\.\d(?:\.\d)?)\b"]),
    "mongodb": ("mongodb", [r"\bmongo(?:db)?[\s:]v?([1-9]\.\d)\b"]),
    "elasticsearch": ("elasticsearch", [r"\belasticsearch[\s:]v?([89]\.\d{1,2}|[6-9])\b"]),
    "electron": ("electron", [r"\belectron(?:@\^?|\s?v?)([1-4]\d|[3-9])\b"]),
    "mariadb": ("mariadb", [r"\bmariadb[\s:-]?v?(1[0-3]\.\d{1,2}|5\.\d|1[0-3])\b"]),
    "jquery": ("jquery", [r"\bjquery(?:@\^?|-|\s?v?)([1-4])\b"]),
}
OS_IMAGE_TOOLS = {"ubuntu", "debian", "alpine"}  # kept after a "-" prefix: image tags ("node:20-alpine3.19")
# Each full pattern is PRE + REJECT + tool regex + PATCH + MARK, giving groups:
#   1 PRE     words before that make it a minimum ("requires", ">=", "since")
#   2 REJECT  text right before the tool name that means it is not the tool: a package name ("pytest-django",
#             "@testing-library/react", "protoc-gen-go") or TypeScript's "module": "Node16". Kept: OS names in
#             image tags ("node:20-alpine3.19", ("cuda-12.1-devel-ubuntu22.04") and paths ("docker.io/library/node:20", "vercel/next.js")
#   3 version
#   4 PATCH   extra version parts ("3.11.4", "18.x")
#   5 MARK    words after that make it a minimum or range ("+", "or later", "3.10-3.12", "is the floor", "以上")
# "minimum" in the output means anything that is not one exact version (minimums, ranges, "and earlier").
PRE = r"((?:>=|≥|>|at least|minimum|min\.?|requires?|required|supports?|since)\s?:?\s?)?"
REJECT = r"((?:@|\w)[\w.@-]*[-/]|module(?:resolution)?[\"']?\s?[:=]?\s?[\"']?)?"
PATCH = r"((?:\.x|\.\d+)*)"
MARK = (r"(\+|\s?\(?\s?(?:(?:sdk|lts|runtime)\s)?(?:or|and)\s(?:later|higher|newer|above|up|greater|earlier|older|lower|below)"
        r"|\s?(?:-|–|—|to)\s?v?\d+(?:\.\d+)*x?|\s(?:lts\s)?(?:is\s)?(?:the\s)?floor|\s?(?:以上|以下|未満|이상|이하|미만)"
        r"|>[&/])?")  # ">&" / ">/": shell redirect ("*.vue 2>/dev/null"), not a version
VERSION_GROUP = 3


def classify(m: re.Match, tool: str) -> str | None:
    """'exact', 'minimum', or None when the match is not really the tool."""
    pre, reject, version, _, mark = m.group(1, 2, 3, 4, 5)
    if reject and tool not in OS_IMAGE_TOOLS and (reject.endswith("-") or "@" in reject or reject.lower().startswith("module")):
        return None  # package name ("pytest-django", "@types/node") or TypeScript module setting
    if mark and mark.endswith("x"):  # "10-20x faster": a speed multiple, not a version range
        return None
    if mark and mark.startswith(">"):  # "App.vue 2>&1": a file name followed by a shell redirect
        return None
    if pre or mark or re.search(r">=|≥|~=", m.group(0)):
        return "minimum"
    return "exact"


def fetch_product(product: str) -> tuple[list, str]:
    req = urllib.request.Request(f"https://endoflife.date/api/v1/products/{product}/",
                                 headers={"User-Agent": "gitskills-replication"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    return data["result"]["releases"], data["schema_version"]


def load_eol(refresh: bool) -> dict:
    """endoflife.date releases per product (API v1), from the cache or (if missing / --refresh-eol) the API.

    Products added to TOOLS after the cache was made are fetched and appended, with their date in `added`;
    products already cached are never re-fetched unless --refresh-eol.
    """
    wanted = sorted({p for p, _ in TOOLS.values()})
    if EOL_CACHE.exists() and not refresh:
        cache = json.loads(EOL_CACHE.read_text())
        missing = [p for p in wanted if p not in cache["products"]]
        for product in missing:
            cache["products"][product], _ = fetch_product(product)
            cache.setdefault("added", {})[product] = date.today().isoformat()
        if missing:
            EOL_CACHE.write_text(json.dumps(cache, indent=1))
            print(f"EOL data: fetched {len(missing)} new products into {EOL_CACHE.name}: {', '.join(missing)}")
        print(f"EOL data: cache {EOL_CACHE.name}, fetched {cache['fetched_at']}"
              + (f" (+{len(cache['added'])} products added later)" if cache.get("added") else ""))
        return cache["products"]
    products, schema = {}, None
    for product in wanted:
        products[product], schema = fetch_product(product)
    EOL_CACHE.write_text(json.dumps({"fetched_at": date.today().isoformat(), "api": "v1", "schema_version": schema,
                                     "products": products}, indent=1))
    print(f"EOL data: fetched {len(products)} products from endoflife.date into {EOL_CACHE.name}")
    return products


def to_date(value) -> date | None:
    return date.fromisoformat(value[:10]) if isinstance(value, str) else None


def major(cycle: str) -> int:
    return int(cycle.split(".")[0])


class Lookup:
    """Cycle lookup per product, using only cycles released by the snapshot."""

    def __init__(self, products: dict):
        self.cycles = {
            p: [c for c in cs if to_date(c.get("releaseDate")) and to_date(c["releaseDate"]) <= SNAPSHOT]
            for p, cs in products.items()
        }
        # A tool "has EOL data" if any of its cycles has an EOL date or is marked EOL. For such a tool, a cycle with
        # neither is still supported (endoflife.date: isEol = false). Only tools with no EOL data at all (React) can't
        # be judged.
        self.has_eol = {p: any(isinstance(c.get("eolFrom"), str) or c.get("isEol") for c in cs)
                        for p, cs in products.items()}

    def __call__(self, product: str, version: str) -> dict | None:
        cycles = self.cycles[product]
        match = [c for c in cycles if c["name"] == version]
        if not match and "." not in version:  # bare major ("Rails 8", "Vue 3"): newest cycle in that major
            match = [c for c in cycles if c["name"].split(".")[0] == version.split(".")[0]]
        if not match:
            return None
        c = max(match, key=lambda c: c["releaseDate"])
        newest = max(cycles, key=lambda c: c["releaseDate"])
        if isinstance(c.get("eolFrom"), str):
            eol_date = to_date(c["eolFrom"])
            stale = eol_date <= SNAPSHOT
        elif c.get("isEol"):  # marked EOL without a date
            eol_date, stale = None, True
        elif self.has_eol[product]:  # not EOL yet (Vue 3.5, Tailwind 4, Go 1.26): supported at the snapshot
            eol_date, stale = None, False
        else:  # the tool has no EOL data at all (React): we can't judge
            eol_date, stale = None, None
        return {
            "cycle": c["name"],
            "eol_date": eol_date,
            "stale": stale,
            "lag_days": (to_date(newest["releaseDate"]) - to_date(c["releaseDate"])).days,
            "majors_behind": len({major(x["name"]) for x in cycles if major(x["name"]) > major(c["name"])}),
        }


def extract(con, all_skills: bool = False) -> pd.DataFrame:
    """One row per distinct (skill, tool, version, kind) mention.

    Default population: distinct skills with history. all_skills: every distinct skill (dedup_primary only).
    """
    where = "a.dedup_primary AND a.content IS NOT NULL" + ("" if all_skills else " AND a.history_fetched = 1")
    patterns = [(tool, PRE + REJECT + rx + PATCH + MARK) for tool, (_, rxs) in TOOLS.items() for rx in rxs]
    cols = ",\n  ".join(
        f"regexp_extract_all(content, '{('(?i)' + rx).replace(chr(39), chr(39) * 2)}', 0) AS m{k}"
        for k, (_, rx) in enumerate(patterns)
    )
    any_match = " OR ".join(f"len(m{k}) > 0" for k in range(len(patterns)))
    rows = con.sql(f"""
        WITH copies AS (SELECT file_sha, count(*) AS copies FROM artifacts GROUP BY 1),
        scanned AS (
          SELECT a.repo_full_name, a.path, a.last_commit_at, c.copies, coalesce(a.history_fetched = 1, false),
                 {cols}
          FROM artifacts a LEFT JOIN copies c USING (file_sha)
          WHERE {where}
        )
        SELECT * FROM scanned WHERE {any_match}
    """).fetchall()
    parsers = [re.compile(rx, re.I | re.A) for _, rx in patterns]  # re.A: ASCII \b and \w, as in RE2
    out, rejected = [], 0
    for repo, path, last_commit, copies, has_history, *lists in rows:
        seen = set()
        for k, matches in enumerate(lists):
            tool = patterns[k][0]
            for text in matches:
                match = parsers[k].match(text)
                kind = classify(match, tool)
                if kind is None:
                    rejected += 1
                    continue
                version = match.group(VERSION_GROUP)
                text = text.strip()
                if (tool, version, kind) in seen:
                    continue
                seen.add((tool, version, kind))
                out.append((repo, path, last_commit, copies, has_history, tool, TOOLS[tool][0], version, kind, text))
    print(f"matches rejected as not the tool (package names, TypeScript settings, speed ratios): {rejected:,}")
    keys = ["repo_full_name", "path", "tool", "version", "kind"]
    df = pd.DataFrame(out, columns=["repo_full_name", "path", "last_commit_at", "copies", "has_history", "tool", "product",
                                    "version", "kind", "matched_text"])
    return df.sort_values(keys, ignore_index=True)  # DuckDB row order varies; sort so outputs repeat


def add_measures(m: pd.DataFrame, lookup: Lookup) -> pd.DataFrame:
    info = [lookup(p, v) or {} for p, v in zip(m["product"], m["version"])]
    m = pd.concat([m, pd.DataFrame(info, index=m.index,
                                   columns=["cycle", "eol_date", "stale", "lag_days", "majors_behind"])], axis=1)
    last = m["last_commit_at"].map(to_date)
    valid = last.map(lambda d: d is not None and d >= VALID_COMMIT_FROM)

    def timing(row_stale, eol, lc, ok):
        if row_stale is not True:
            return None
        if eol is None or not ok:
            return "unknown"
        return "born" if eol <= lc else "went"

    m["timing"] = [timing(s, e, lc, ok) for s, e, lc, ok in zip(m["stale"], m["eol_date"], last, valid)]
    m["valid_last_commit"] = valid
    return m


def add_newest(m: pd.DataFrame) -> pd.DataFrame:
    """Newest-version rule: a stale mention counts only if the skill names no newer version of the same tool.

    When a skill names two versions of a tool, the older one is usually the "from" side of a migration, a
    "not supported" warning, a comparison column or a changelog entry. `superseded` = a newer version of the same
    tool (exact or minimum mention) is in the same skill. `stale_newest` is `stale` with superseded stale mentions
    set to False (no-EOL-data mentions stay None, so the judgeable skills are the same).
    """
    newest_lag = m.groupby(["repo_full_name", "path", "tool"])["lag_days"].transform("min")
    m["superseded"] = m["lag_days"] > newest_lag
    drop = m["superseded"] & (m["stale"] == True)  # noqa: E712
    m["stale_newest"] = m["stale"].where(~drop, False)
    m["timing_newest"] = m["timing"].where(~drop, None)
    return m


MEASURES = {"any_mention": ("stale", "timing"), "newest_version": ("stale_newest", "timing_newest")}


def skill_table(m: pd.DataFrame, measure: str = "any_mention") -> pd.DataFrame:
    """Skill-level flags: judgeable, stale, born / went / unknown timing, max lag."""
    stale_col, timing_col = MEASURES[measure]
    g = m.groupby(["repo_full_name", "path"], sort=False)
    s = pd.DataFrame({
        "copies": g["copies"].first(),
        "judgeable": g[stale_col].agg(lambda x: x.notna().any()),
        "stale": g[stale_col].agg(lambda x: (x == True).any()),  # noqa: E712
        "any_born": g[timing_col].agg(lambda x: (x == "born").any()),
        "any_went": g[timing_col].agg(lambda x: (x == "went").any()),
        "max_lag_days": g["lag_days"].max(),
    })
    s["born"] = s["stale"] & s["any_born"]
    s["went"] = s["stale"] & ~s["any_born"] & s["any_went"]
    s["unknown_timing"] = s["stale"] & ~s["born"] & ~s["went"]
    return s


def summarize(m: pd.DataFrame, measure: str) -> dict:
    s = skill_table(m, measure)
    j = int(s["judgeable"].sum())
    return {
        "mentions": len(m),
        "skills": len(s),
        "judgeable_skills": j,
        "stale_skills": int(s["stale"].sum()),
        "stale_share": s["stale"].sum() / j if j else None,
        "born_stale": int(s["born"].sum()),
        "went_stale": int(s["went"].sum()),
        "unknown_timing": int(s["unknown_timing"].sum()),
        "median_lag_days": m["lag_days"].median(),
    }


def fetch_content(con, keys: pd.DataFrame) -> dict:
    """{(repo_full_name, path): content} for the given skills."""
    con.register("sample_keys", keys[["repo_full_name", "path"]].drop_duplicates())
    return dict(((r, p), c) for r, p, c in con.sql(
        "SELECT a.repo_full_name, a.path, a.content FROM artifacts a JOIN sample_keys USING (repo_full_name, path) "
        "WHERE a.history_fetched = 1 AND a.dedup_primary").fetchall())


def precision_sample(con, m: pd.DataFrame) -> None:
    """Random mentions with context, for hand-labelling; reports precision if a labelled copy exists."""
    sample = m.sample(n=min(PRECISION_N, len(m)), random_state=SEED)[
        ["repo_full_name", "path", "tool", "version", "kind", "matched_text"]].reset_index(drop=True)
    content = fetch_content(con, sample)

    def context(row):
        text = content.get((row.repo_full_name, row.path)) or ""
        i = text.lower().find(row.matched_text.lower())
        return " ".join(text[max(0, i - 80): i + len(row.matched_text) + 80].split()) if i >= 0 else ""

    sample["context"] = [context(r) for r in sample.itertuples()]
    sample["correct"] = ""  # fill with 1 (right tool, version and kind) or 0
    sample.to_csv(OUT / "precision_sample.csv", index=False)
    print(f"\nprecision sample: {len(sample)} mentions -> precision_sample.csv "
          f"(label 'correct' and save as {PRECISION_LABELS.relative_to(HERE.parents[1])})")
    if PRECISION_LABELS.exists():
        lab = pd.read_csv(PRECISION_LABELS)
        lab = lab[lab["correct"].isin([0, 1])]
        rows = [("all", len(lab), lab["correct"].mean())] + [
            (k, len(g), g["correct"].mean()) for k, g in lab.groupby("kind")]
        pd.DataFrame(rows, columns=["kind", "labelled", "precision"]).to_csv(OUT / "tool_precision.csv", index=False)
        for k, n, p in rows:
            print(f"  precision ({k}): {p:.1%} of {n}")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score 95% interval for k successes out of n."""
    if n == 0:
        return float("nan"), float("nan")
    p, d = k / n, 1 + z * z / n
    centre, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return centre - half, centre + half


HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.*)$", re.M)


def instruction_sample(con, exact: pd.DataFrame) -> None:
    """Stratified sample of stale skills (exact mentions), for hand-labelling whether the skill *instructs* the
    agent to use an EOL version; reports a stratified estimate if a labelled copy exists.

    Stratum A: still stale under the newest-version rule. Stratum B: stale only through superseded mentions.
    """
    keys = ["repo_full_name", "path"]
    st = exact[exact["stale"] == True]  # noqa: E712
    still = st.groupby(keys, sort=True)["stale_newest"].agg(lambda x: (x == True).any())  # noqa: E712
    pop = {"A": still[still].index.to_frame(index=False), "B": still[~still].index.to_frame(index=False)}
    picked = pd.concat([pop[s].sample(n=min(n, len(pop[s])), random_state=SEED).assign(stratum=s)
                        for s, n in INSTRUCTION_N.items()], ignore_index=True)
    content = fetch_content(con, picked)

    def context(text: str, matched: str) -> tuple[str, str]:
        i = text.lower().find(matched.lower())
        if i < 0:
            return "", ""
        heads = list(HEADING.finditer(text, 0, i))
        snippet = text[max(0, i - 200): i] + "⟦" + text[i: i + len(matched)] + "⟧" + text[i + len(matched): i + len(matched) + 200]
        return (heads[-1].group(1).strip() if heads else ""), " ".join(snippet.split())

    rows = []
    for r in picked.itertuples():
        mine = st[(st["repo_full_name"] == r.repo_full_name) & (st["path"] == r.path)]
        # the mentions that make the skill stale under the stratum's rule
        mine = mine[mine["stale_newest"] == True] if r.stratum == "A" else mine  # noqa: E712
        text = content.get((r.repo_full_name, r.path)) or ""
        row = {"sample_id": len(rows), "stratum": r.stratum, "repo_full_name": r.repo_full_name, "path": r.path,
               "stale_mentions": "; ".join(f"{t} {v}" for t, v in zip(mine["tool"], mine["version"]))}
        tools = set(mine["tool"])  # every version of those tools named in the skill
        allv = exact[(exact["repo_full_name"] == r.repo_full_name) & (exact["path"] == r.path)
                     & exact["tool"].isin(tools)]
        row["versions_in_skill"] = "; ".join(sorted({f"{t} {v}" for t, v in zip(allv["tool"], allv["version"])}))
        for j, mt in enumerate(mine["matched_text"].head(2), start=1):
            row[f"mention_{j}"] = mt
            row[f"heading_{j}"], row[f"context_{j}"] = context(text, mt)
        rows.append(row)
    cols = ["sample_id", "stratum", "repo_full_name", "path", "stale_mentions", "versions_in_skill",
            "mention_1", "heading_1", "context_1", "mention_2", "heading_2", "context_2"]
    sample = pd.DataFrame(rows).reindex(columns=cols)
    sample["instructs"] = ""  # fill with 1 (tells the agent to use / target this EOL version) or 0
    sample.to_csv(OUT / "instruction_sample.csv", index=False)
    print(f"\ninstruction sample: {len(sample)} stale skills (A: {(sample.stratum == 'A').sum()}, "
          f"B: {(sample.stratum == 'B').sum()}) -> instruction_sample.csv "
          f"(label 'instructs' and save as {INSTRUCTION_LABELS.relative_to(HERE.parents[1])})")

    if not INSTRUCTION_LABELS.exists():
        return
    lab = pd.read_csv(INSTRUCTION_LABELS)
    lab = lab[lab["instructs"].isin([0, 1])]
    judgeable = int(skill_table(exact)["judgeable"].sum())
    out, total, var = [], 0.0, 0.0
    for s in INSTRUCTION_N:
        big_n, g = len(pop[s]), lab[lab["stratum"] == s]
        n, k = len(g), int(g["instructs"].sum())
        p = k / n if n else float("nan")
        lo, hi = wilson(k, n)
        out.append({"stratum": s, "stale_skills": big_n, "labelled": n, "instructs": k, "share": p,
                    "share_ci_low": lo, "share_ci_high": hi, "est_skills": big_n * p})
        total += big_n * p
        var += big_n ** 2 * (1 - n / big_n) * p * (1 - p) / (n - 1) if n > 1 else float("nan")  # with FPC
    half = 1.96 * math.sqrt(var)
    out.append({"stratum": "total", "stale_skills": sum(len(v) for v in pop.values()), "labelled": len(lab),
                "instructs": int(lab["instructs"].sum()), "est_skills": total,
                "est_skills_ci_low": total - half, "est_skills_ci_high": total + half, "judgeable_skills": judgeable,
                "est_share_of_judgeable": total / judgeable, "est_share_ci_low": (total - half) / judgeable,
                "est_share_ci_high": (total + half) / judgeable})
    est = pd.DataFrame(out)
    est.to_csv(OUT / "tool_instruction_estimate.csv", index=False)
    print(est.to_string(index=False, float_format=lambda x: f"{x:.3f}"))


def all_skills_robustness(con, lookup: Lookup) -> None:
    """Robustness check: the primary EOL rate on every distinct skill, not only those with history.

    The stale rate needs no commit history (only born vs. went does), so it can be computed for all distinct skills.
    Skills with history (the main population) are compared with skills without history by a chi-square test on
    the 2x2 table stale / not stale (the two groups are disjoint; the all-skills row is their union).
    """
    pops = dict(con.sql("SELECT coalesce(history_fetched = 1, false), count(*) FROM artifacts "
                        "WHERE dedup_primary AND content IS NOT NULL GROUP BY 1").fetchall())
    print(f"distinct skills: {sum(pops.values()):,} (with history {pops.get(True, 0):,}, "
          f"without {pops.get(False, 0):,})")
    m = add_measures(extract(con, all_skills=True), lookup)
    m = add_newest(m[m["cycle"].notna()].copy())
    rows = []
    for measure in MEASURES:
        for mode, sub in [("exact", m[m["kind"] == "exact"]), ("all", m)]:
            s = skill_table(sub, measure)
            s["has_history"] = sub.groupby(["repo_full_name", "path"], sort=False)["has_history"].first()
            j = s[s["judgeable"]]
            table = [[int(j[j["has_history"] == h]["stale"].sum()), int((~j[j["has_history"] == h]["stale"]).sum())]
                     for h in (True, False)]
            chi2, p, _, _ = chi2_contingency(table)
            for group, hist in [("all skills", None), ("with history", True), ("without history", False)]:
                g = s if hist is None else s[s["has_history"] == hist]
                judge, stale = int(g["judgeable"].sum()), int(g["stale"].sum())
                rows.append({"measure": measure, "mentions_used": mode, "group": group,
                             "skills_in_population": sum(pops.values()) if hist is None else pops.get(hist, 0),
                             "skills_with_mention": len(g), "judgeable_skills": judge, "stale_skills": stale,
                             "stale_share": stale / judge if judge else None,
                             "chi2_history_vs_not": chi2, "chi2_p": p})
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "tool_staleness_all_skills.csv", index=False)
    print(out.to_string(index=False, float_format=lambda x: f"{x:.4g}"))
    print(f"wrote {OUT / 'tool_staleness_all_skills.csv'}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh-eol", action="store_true", help="re-fetch endoflife.date data into the cache")
    ap.add_argument("--all-skills", action="store_true",
                    help="robustness check only: stale rate on all distinct skills (writes tool_staleness_all_skills.csv)")
    args = ap.parse_args()

    lookup = Lookup(load_eol(args.refresh_eol))
    con = connect()
    if args.all_skills:
        all_skills_robustness(con, lookup)
        return
    total, pop = con.sql("SELECT count(*), count(*) FILTER (WHERE history_fetched = 1 AND dedup_primary "
                         "AND content IS NOT NULL) FROM artifacts").fetchall()[0]
    print(f"artifacts: {total:,}; distinct skills with history: {pop:,}; skipped: {total - pop:,}")

    m = add_measures(extract(con), lookup)
    unmatched = m["cycle"].isna()
    print(f"versioned mentions: {len(m):,} in {m.groupby(['repo_full_name', 'path']).ngroups:,} skills; "
          f"version not on endoflife.date (dropped): {unmatched.sum():,}")
    m = add_newest(m[~unmatched].copy())
    bad = (~m.drop_duplicates(["repo_full_name", "path"])["valid_last_commit"]).sum()
    print(f"skills with last_commit_at missing or before {VALID_COMMIT_FROM} (timing unknown): {bad:,}")
    m.drop(columns=["valid_last_commit", "has_history"]).to_csv(OUT / "tool_mentions.csv", index=False)

    # Summary: both measures (any stale mention; newest-version rule), exact versions (primary) and all mentions,
    # overall and per tool.
    exact = m[m["kind"] == "exact"]
    rows = []
    for measure in MEASURES:
        for mode, sub in [("exact", exact), ("all", m)]:
            rows.append({"measure": measure, "mentions_used": mode, "tool": "ALL", **summarize(sub, measure)})
            for tool in TOOLS:
                if (sub["tool"] == tool).any():
                    rows.append({"measure": measure, "mentions_used": mode, "tool": tool,
                                 **summarize(sub[sub["tool"] == tool], measure)})
    summary = pd.DataFrame(rows)
    summary.to_csv(OUT / "tool_staleness_summary.csv", index=False)
    print("\n" + summary[summary["tool"] == "ALL"].to_string(index=False, float_format=lambda x: f"{x:.3f}"))

    # Backup measure: majors behind (exact mentions).
    mb = exact["majors_behind"].value_counts().sort_index().rename_axis("majors_behind").reset_index(name="mentions")
    mb.to_csv(OUT / "tool_majors_behind.csv", index=False)
    print("\nmajors behind (exact mentions):", dict(zip(mb["majors_behind"], mb["mentions"])))

    # Copied (COPIED_MIN+ copies) vs. all other skills, exact mentions, for both measures.
    group_pop = dict(con.sql(f"""
        WITH c AS (SELECT file_sha, count(*) AS copies FROM artifacts GROUP BY 1)
        SELECT c.copies >= {COPIED_MIN}, count(*) FROM artifacts a JOIN c USING (file_sha)
        WHERE a.history_fetched = 1 AND a.dedup_primary AND a.content IS NOT NULL GROUP BY 1
    """).fetchall())
    comps = []
    for measure in MEASURES:
        s = skill_table(exact, measure)
        s["copied"] = s["copies"] >= COPIED_MIN
        j = s[s["judgeable"]]
        table = [[int(j[j["copied"] == g]["stale"].sum()), int((~j[j["copied"] == g]["stale"]).sum())]
                 for g in (True, False)]
        odds, p_fisher = fisher_exact(table)
        lag_c, lag_r = s.loc[s["copied"], "max_lag_days"].dropna(), s.loc[~s["copied"], "max_lag_days"].dropna()
        u, p_mw = mannwhitneyu(lag_c, lag_r, alternative="two-sided")  # lag does not depend on the measure
        comp = pd.DataFrame([
            {"measure": measure, "group": f"copied {COPIED_MIN}+", "skills_in_population": group_pop.get(True, 0),
             "skills_with_mention": int(s["copied"].sum()), "judgeable": sum(table[0]), "stale": table[0][0],
             "stale_share": table[0][0] / sum(table[0]), "median_max_lag_days": lag_c.median()},
            {"measure": measure, "group": "rest", "skills_in_population": group_pop.get(False, 0),
             "skills_with_mention": int((~s["copied"]).sum()), "judgeable": sum(table[1]), "stale": table[1][0],
             "stale_share": table[1][0] / sum(table[1]), "median_max_lag_days": lag_r.median()},
        ])
        comp["fisher_odds_ratio"], comp["fisher_p"] = odds, p_fisher
        comp["mannwhitney_u"], comp["mannwhitney_p"] = u, p_mw
        comps.append(comp)
    comp = pd.concat(comps, ignore_index=True)
    comp.to_csv(OUT / "tool_copied_vs_rest.csv", index=False)
    print(f"\ncopied ({COPIED_MIN}+ copies) vs. rest, exact mentions:")
    print(comp.to_string(index=False, float_format=lambda x: f"{x:.4g}"))

    precision_sample(con, m)
    instruction_sample(con, exact)

    # Figure: technical lag of exact mentions, split by EOL status.
    years = exact["lag_days"] / 365.25
    groups = [(exact["stale"] == True, "past EOL"), (exact["stale"] == False, "supported"),  # noqa: E712
              (exact["stale"].isna(), "no EOL data")]
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.hist([years[g] for g, _ in groups], bins=40, range=(0, 10), stacked=True, label=[lbl for _, lbl in groups])
    ax.set_xlabel("Years between mentioned version and newest release at snapshot")
    ax.set_ylabel("Mentions")
    ax.set_title(f"Tool version lag, exact mentions (n = {len(exact):,})")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "tool_lag_hist.png", dpi=150)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
