#!/usr/bin/env python3
"""RQ3: Bundled executable scripts in GitSkills and how widely they are copied.

Run from the repository root:
    python analysis/rq3_bundled_scripts/run.py

After hand-labeling results/rq3_bundled_scripts/audit_sample.csv (adding a
`manual_category` column) and saving it to
analysis/rq3_bundled_scripts/audit_labeled.csv, re-run this script to compute
classifier agreement (accuracy, precision/recall, Cohen's kappa).
"""

from __future__ import annotations

import ast
import csv
import os
import random
import re
import sys
import warnings
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from tqdm import tqdm

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from gitskills.db import PARQUET_ROOT, connect  # noqa: E402
from gitskills.paths import results_dir  # noqa: E402

SCRIPT_EXTS = {
    ".sh", ".bash", ".zsh",
    ".py",
    ".js", ".mjs", ".cjs", ".ts",
    ".ps1", ".bat", ".cmd",
    ".rb", ".pl",
}

CATEGORY_PRIORITY = {
    "uninspectable": 0,
    "read_only": 1,
    "modify_system": 2,
    "use_network": 3,
}
TIERS = ["read_only", "modify_system", "use_network"]
SEED = 42
MAX_CHARS = 100_000  # Safety cap against huge/minified files

# Pre-compiled per-language regex rules (much faster than recompiling per script)
PY_SUBPROCESS_NET_RE = re.compile(r"\b(curl|wget|pip3?\s+install|npm\s+install)\b")

SHELL_NET_RE = re.compile(
    r"\b(curl|wget|nc|netcat|ssh|scp|sftp|rsync|ftp|telnet|"
    r"git\s+(clone|fetch|pull|push)|pip3?\s+install|npm\s+install|"
    r"yarn\s+add|apt(-get)?\s+install|brew\s+install|gh\s+)\b"
)
SHELL_MOD_RE = re.compile(
    r"(\b(rm|mv|cp|chmod|chown|mkdir|rmdir|touch|tee|dd|ln|truncate|mktemp|eval)\b"
    r"|\bsed\s+-i\b|(?<![0-9&])>>?(?!&))"
)

JS_NET_RE = re.compile(
    r"\b(fetch\s*\(|axios|xmlhttprequest|websocket|http\.request|https\.request|"
    r"http\.get|https\.get|net\.connect|got\s*\(|superagent)\b"
)
JS_MOD_RE = re.compile(
    r"\b(writefile|writefilesync|appendfile|appendfilesync|unlink|unlinksync|"
    r"rmsync|rmdir|mkdir|chmod|rename|copyfile|child_process|execsync|spawn|spawnsync)\b"
)

WIN_NET_RE = re.compile(
    r"\b(invoke-webrequest|invoke-restmethod|iwr|irm|start-bitstransfer|"
    r"net\.webclient|curl|wget)\b"
)
WIN_MOD_RE = re.compile(
    r"(\b(remove-item|set-content|add-content|out-file|new-item|move-item|copy-item|"
    r"del|erase|rmdir|rd|mkdir|md|move|xcopy|robocopy|reg\s+add|reg\s+delete)\b|>>?)"
)

OTHER_NET_RE = re.compile(
    r"\b(net::http|open-uri|httparty|faraday|lwp::useragent|http::tiny|"
    r"requests|urllib|socket|curl|wget)\b|https?://"
)
OTHER_MOD_RE = re.compile(
    r"\b(file\.write|file\.delete|fileutils|unlink|rmdir|mkdir|chmod|chown|"
    r"system\s*\(|exec\s*\(|subprocess|shutil|os\.remove)\b"
)

PY_NET_MODULES = {
    "requests", "urllib", "urllib3", "http", "httpx", "aiohttp",
    "socket", "ftplib", "paramiko", "smtplib", "websockets", "grpc",
}
PY_MOD_MODULES = {"shutil", "subprocess", "tempfile"}
PY_MOD_FUNCS = {
    "remove", "unlink", "rmdir", "removedirs", "mkdir", "makedirs",
    "rename", "replace", "chmod", "chown", "system", "popen",
    "write_text", "write_bytes", "rmtree", "copy", "copy2", "copytree",
    "move", "Popen", "check_call", "check_output", "run",
}


# ---------------------------------------------------------------------------
# Static analysis (NEVER execute dataset scripts)
# ---------------------------------------------------------------------------

def _strip_comment_lines(text: str, ext: str) -> str:
    """Fast O(n) removal of comment-only lines (safe against minified lines)."""
    if ext in {".py", ".sh", ".bash", ".zsh", ".rb", ".pl", ".ps1"}:
        return "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))
    if ext in {".js", ".mjs", ".cjs", ".ts"}:
        return "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("//"))
    if ext in {".bat", ".cmd"}:
        out = []
        for ln in text.splitlines():
            s = ln.lstrip().lower()
            if s.startswith("::") or s.startswith("rem ") or s == "rem":
                continue
            out.append(ln)
        return "\n".join(out)
    return text


def _classify_python_ast(text: str) -> str | None:
    """Use Python AST for higher precision on imports and file/process/network calls."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", SyntaxWarning)
            tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):
        return None

    has_network = False
    has_modify = False

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in PY_NET_MODULES:
                    has_network = True
                elif root in PY_MOD_MODULES:
                    has_modify = True
        elif isinstance(node, ast.ImportFrom) and node.module:
            root = node.module.split(".")[0]
            if root in PY_NET_MODULES:
                has_network = True
            elif root in PY_MOD_MODULES:
                has_modify = True
        elif isinstance(node, ast.Call):
            func_name = None
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                func_name = node.func.attr

            if func_name == "open":
                mode = None
                if len(node.args) >= 2 and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str):
                    mode = node.args[1].value
                for kw in node.keywords:
                    if kw.arg == "mode" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                        mode = kw.value.value
                if mode and any(ch in mode for ch in ("w", "a", "x", "+")):
                    has_modify = True
            elif func_name in PY_MOD_FUNCS:
                has_modify = True
            elif func_name in {"urlopen", "urlretrieve"}:
                has_network = True

    if has_network:
        return "use_network"
    if has_modify:
        return "modify_system"
    return "read_only"


def classify_script(content: str | None, ext: str) -> str:
    """Statically sort a script into use_network, modify_system, read_only, or uninspectable."""
    if content is None:
        return "uninspectable"
    text = str(content)
    if not text.strip():
        return "uninspectable"
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS]

    ext = ext.lower()

    if ext == ".py":
        ast_cat = _classify_python_ast(text)
        if ast_cat is not None:
            if ast_cat != "use_network":
                low = _strip_comment_lines(text, ext).lower()
                if PY_SUBPROCESS_NET_RE.search(low):
                    return "use_network"
            return ast_cat

    low = _strip_comment_lines(text, ext).lower()

    if ext in {".sh", ".bash", ".zsh"}:
        net_re, mod_re = SHELL_NET_RE, SHELL_MOD_RE
    elif ext in {".js", ".mjs", ".cjs", ".ts"}:
        net_re, mod_re = JS_NET_RE, JS_MOD_RE
    elif ext in {".ps1", ".bat", ".cmd"}:
        net_re, mod_re = WIN_NET_RE, WIN_MOD_RE
    else:
        net_re, mod_re = OTHER_NET_RE, OTHER_MOD_RE

    if net_re.search(low):
        return "use_network"
    if mod_re.search(low):
        return "modify_system"
    return "read_only"


# ---------------------------------------------------------------------------
# Helpers for statistics & audit
# ---------------------------------------------------------------------------

def summary_stats(series: pd.Series) -> dict[str, float]:
    arr = series.dropna().to_numpy()
    if len(arr) == 0:
        return {"n": 0, "mean": np.nan, "median": np.nan, "iqr": np.nan, "p95": np.nan, "max": np.nan, "pct_copied_ge2": np.nan}
    q75, q25 = np.percentile(arr, [75, 25])
    return {
        "n": int(len(arr)),
        "mean": float(np.mean(arr)),
        "median": float(np.median(arr)),
        "iqr": float(q75 - q25),
        "p95": float(np.percentile(arr, 95)),
        "max": int(np.max(arr)),
        "pct_copied_ge2": float(np.mean(arr >= 2) * 100.0),
    }


def mwu_with_effect(a: pd.Series, b: pd.Series) -> dict[str, float]:
    a_arr, b_arr = a.dropna().to_numpy(), b.dropna().to_numpy()
    if len(a_arr) == 0 or len(b_arr) == 0:
        return {"u_stat": np.nan, "p_value": np.nan, "rank_biserial_r": np.nan}
    res = stats.mannwhitneyu(a_arr, b_arr, alternative="two-sided")
    r = 1.0 - (2.0 * res.statistic) / (len(a_arr) * len(b_arr))
    return {"u_stat": float(res.statistic), "p_value": float(res.pvalue), "rank_biserial_r": float(r)}


def evaluate_manual_audit(audit_path: Path, out_dir: Path) -> None:
    if not audit_path.exists():
        print(f"No manual audit file at {audit_path} yet; label audit_sample.csv and save it there to compute agreement.")
        return
    df = pd.read_csv(audit_path)
    if "manual_category" not in df.columns or df["manual_category"].isna().all():
        print(f"{audit_path} found, but `manual_category` is empty.")
        return
    df = df.dropna(subset=["predicted_category", "manual_category"])
    y_pred = df["predicted_category"].astype(str).str.strip()
    y_true = df["manual_category"].astype(str).str.strip()

    accuracy = float((y_pred == y_true).mean())
    labels = sorted(set(y_true) | set(y_pred))
    cm = pd.crosstab(y_true, y_pred).reindex(index=labels, columns=labels, fill_value=0)
    total = cm.values.sum()
    p_o = np.trace(cm.values) / total
    p_e = ((cm.sum(axis=0).values * cm.sum(axis=1).values).sum()) / (total ** 2)
    kappa = (p_o - p_e) / (1.0 - p_e) if p_e < 1.0 else 1.0

    rows = []
    for lbl in TIERS:
        tp = int(((y_pred == lbl) & (y_true == lbl)).sum())
        fp = int(((y_pred == lbl) & (y_true != lbl)).sum())
        fn = int(((y_pred != lbl) & (y_true == lbl)).sum())
        prec = tp / (tp + fp) if (tp + fp) else np.nan
        rec = tp / (tp + fn) if (tp + fn) else np.nan
        rows.append({"category": lbl, "tp": tp, "fp": fp, "fn": fn, "precision": prec, "recall": rec})

    summary = pd.DataFrame(rows)
    summary["overall_accuracy"] = accuracy
    summary["cohens_kappa"] = kappa
    summary["n_audited"] = int(total)
    summary.to_csv(out_dir / "audit_agreement.csv", index=False)
    print(f"\nManual audit agreement (n={total}): accuracy={accuracy:.3f}, Cohen's kappa={kappa:.3f}")


# ---------------------------------------------------------------------------
# Main analysis
# ---------------------------------------------------------------------------

def main() -> None:
    rng = random.Random(SEED)
    out_dir = results_dir("rq3_bundled_scripts")
    con = connect()

    # 1. Build distinct-skill table with copy counts & repo counts (fast, no text blobs)
    print("Aggregating copy counts per distinct skill (file_sha)...", flush=True)
    skills_df = con.execute("""
        WITH copies AS (
            SELECT
                file_sha,
                COUNT(*) AS copy_count,
                COUNT(DISTINCT repo_full_name) AS repo_count
            FROM artifacts
            GROUP BY file_sha
        ),
        primary_rows AS (
            SELECT
                file_sha,
                repo_full_name,
                path,
                COALESCE(CAST(has_scripts AS BOOLEAN), FALSE) AS has_scripts_flag,
                COALESCE(CAST(composition_fetched AS BOOLEAN), TRUE) AS composition_fetched,
                COALESCE(CAST(composition_truncated AS BOOLEAN), FALSE) AS composition_truncated
            FROM artifacts
            WHERE CAST(dedup_primary AS BOOLEAN) = TRUE
            QUALIFY ROW_NUMBER() OVER (PARTITION BY file_sha ORDER BY repo_full_name, path) = 1
        )
        SELECT p.*, c.copy_count, c.repo_count
        FROM primary_rows p
        JOIN copies c USING (file_sha)
        ORDER BY file_sha  -- fixed row order so the seeded random sample is reproducible
    """).df()

    n_distinct = len(skills_df)
    n_occurrences = int(skills_df["copy_count"].sum())
    print(f"Distinct skills: {n_distinct:,} | Total occurrences: {n_occurrences:,}", flush=True)

    # Fast O(1) lookup from (repo_full_name, path) -> file_sha (avoids giant SQL hash join)
    print("Building primary skill lookup index...", flush=True)
    primary_lookup = dict(
        zip(
            zip(skills_df["repo_full_name"], skills_df["path"]),
            skills_df["file_sha"],
        )
    )

    # 2. Process artifact_siblings one Parquet part at a time (low RAM + instant progress)
    sibling_parts = sorted((PARQUET_ROOT / "artifact_siblings").glob("*.parquet"))
    if not sibling_parts:
        raise FileNotFoundError(f"No Parquet parts found in {PARQUET_ROOT / 'artifact_siblings'}")

    ext_filter_sql = " OR ".join(f"ends_with(lower(entry_name), '{e}')" for e in sorted(SCRIPT_EXTS))

    ext_script_counts: Counter[str] = Counter()
    ext_skill_sets: dict[str, set[str]] = defaultdict(set)
    script_cat_counts: Counter[str] = Counter()
    skipped_reasons: Counter[str] = Counter()
    skill_max_cat: dict[str, str] = {}

    sample_per_tier = 20
    reservoirs: dict[str, list[dict]] = {t: [] for t in TIERS}
    seen_per_tier: Counter[str] = Counter()
    total_scripts = 0

    print(f"Scanning {len(sibling_parts)} artifact_siblings Parquet part(s)...", flush=True)
    for part in tqdm(sibling_parts, desc="Processing sibling parts", unit="part"):
        rows = con.execute(f"""
            SELECT repo_full_name, artifact_path, entry_name, content, skipped_reason
            FROM read_parquet('{part.as_posix()}')
            WHERE entry_type = 'file'
              AND ({ext_filter_sql})
            ORDER BY repo_full_name, artifact_path, entry_name  -- fixed order so the audit reservoir sample is reproducible
        """).fetchall()

        for repo, artifact_path, entry_name, content, skipped_reason in rows:
            file_sha = primary_lookup.get((repo, artifact_path))
            if file_sha is None:
                continue

            ext = os.path.splitext(entry_name)[1].lower()
            if ext not in SCRIPT_EXTS:
                continue

            total_scripts += 1
            ext_script_counts[ext] += 1
            ext_skill_sets[ext].add(file_sha)

            cat = classify_script(content, ext)
            script_cat_counts[cat] += 1
            if cat == "uninspectable":
                skipped_reasons[str(skipped_reason or "empty_or_null")] += 1

            prev = skill_max_cat.get(file_sha)
            if prev is None or CATEGORY_PRIORITY[cat] > CATEGORY_PRIORITY[prev]:
                skill_max_cat[file_sha] = cat

            if cat in reservoirs:
                seen_per_tier[cat] += 1
                if len(reservoirs[cat]) < sample_per_tier:
                    reservoirs[cat].append({
                        "file_sha": file_sha,
                        "repo_full_name": repo,
                        "entry_name": entry_name,
                        "ext": ext,
                        "predicted_category": cat,
                        "manual_category": "",
                        "notes": "",
                        "content_preview": str(content)[:1500].replace("\r", ""),
                    })
                else:
                    j = rng.randint(0, seen_per_tier[cat] - 1)
                    if j < sample_per_tier:
                        reservoirs[cat][j] = {
                            "file_sha": file_sha,
                            "repo_full_name": repo,
                            "entry_name": entry_name,
                            "ext": ext,
                            "predicted_category": cat,
                            "manual_category": "",
                            "notes": "",
                            "content_preview": str(content)[:1500].replace("\r", ""),
                        }

    con.close()
    del primary_lookup
    print(f"Classified {total_scripts:,} bundled script files across {len(skill_max_cat):,} distinct skills.", flush=True)

    if skipped_reasons:
        pd.DataFrame(
            [{"skipped_reason": k, "script_files": v} for k, v in skipped_reasons.most_common()]
        ).to_csv(out_dir / "uninspectable_reasons.csv", index=False)

    # Attach script presence and risk tier to skills_df
    skills_df["has_detected_script"] = skills_df["file_sha"].isin(skill_max_cat)
    skills_df["script_category"] = skills_df["file_sha"].map(skill_max_cat).fillna("no_script")

    # 3. Save extension breakdown
    ext_rows = []
    for ext, cnt in ext_script_counts.most_common():
        n_sk = len(ext_skill_sets[ext])
        ext_rows.append({
            "extension": ext,
            "script_files": cnt,
            "distinct_skills": n_sk,
            "pct_of_all_distinct_skills": n_sk / n_distinct * 100.0,
        })
    ext_df = pd.DataFrame(ext_rows)
    ext_df.to_csv(out_dir / "scripts_by_extension.csv", index=False)

    # 4. Compare with vs. without scripts + across capability tiers
    group_rows = []
    for label, subset in [
        ("all_distinct_skills", skills_df),
        ("no_script", skills_df[~skills_df["has_detected_script"]]),
        ("any_script", skills_df[skills_df["has_detected_script"]]),
        ("read_only", skills_df[skills_df["script_category"] == "read_only"]),
        ("modify_system", skills_df[skills_df["script_category"] == "modify_system"]),
        ("use_network", skills_df[skills_df["script_category"] == "use_network"]),
        ("uninspectable", skills_df[skills_df["script_category"] == "uninspectable"]),
    ]:
        st = summary_stats(subset["copy_count"])
        st["group"] = label
        st["share_of_distinct_skills_pct"] = len(subset) / n_distinct * 100.0
        st["median_repos"] = float(subset["repo_count"].median()) if len(subset) else np.nan
        group_rows.append(st)

    summary_df = pd.DataFrame(group_rows)
    summary_df.to_csv(out_dir / "copy_spread_summary.csv", index=False)

    # 5. Statistical tests (full dataset)
    test_rows = []
    res_with_vs_without = mwu_with_effect(
        skills_df.loc[skills_df["has_detected_script"], "copy_count"],
        skills_df.loc[~skills_df["has_detected_script"], "copy_count"],
    )
    test_rows.append({"comparison": "any_script vs no_script (full)", "test": "Mann-Whitney U", **res_with_vs_without})

    tier_arrays = [
        skills_df.loc[skills_df["script_category"] == t, "copy_count"].to_numpy()
        for t in TIERS
        if (skills_df["script_category"] == t).any()
    ]
    if len(tier_arrays) >= 2:
        kw_stat, kw_p = stats.kruskal(*tier_arrays)
        test_rows.append({"comparison": "across_3_tiers (full)", "test": "Kruskal-Wallis", "u_stat": float(kw_stat), "p_value": float(kw_p), "rank_biserial_r": np.nan})

    for a, b in [("use_network", "read_only"), ("modify_system", "read_only"), ("use_network", "modify_system")]:
        res = mwu_with_effect(
            skills_df.loc[skills_df["script_category"] == a, "copy_count"],
            skills_df.loc[skills_df["script_category"] == b, "copy_count"],
        )
        test_rows.append({"comparison": f"{a} vs {b} (full)", "test": "Mann-Whitney U", **res})

    # 6. Top-copied skills vs. Random sample (N=10,000)
    top_threshold = max(10, int(np.percentile(skills_df["copy_count"], 99)))
    top_df = skills_df[skills_df["copy_count"] >= top_threshold]
    rand_n = min(10_000, len(skills_df))
    rand_df = skills_df.sample(n=rand_n, random_state=SEED)

    cohort_rows = []
    for cohort_name, cdf in [(f"top_copied_ge_{top_threshold}", top_df), (f"random_sample_n{rand_n}", rand_df)]:
        n_c = len(cdf)
        cohort_rows.append({
            "cohort": cohort_name,
            "n_skills": n_c,
            "pct_with_script": float(cdf["has_detected_script"].mean() * 100.0) if n_c else np.nan,
            "pct_read_only": float((cdf["script_category"] == "read_only").mean() * 100.0) if n_c else np.nan,
            "pct_modify_system": float((cdf["script_category"] == "modify_system").mean() * 100.0) if n_c else np.nan,
            "pct_use_network": float((cdf["script_category"] == "use_network").mean() * 100.0) if n_c else np.nan,
            "median_copies": float(cdf["copy_count"].median()) if n_c else np.nan,
        })
    cohort_df = pd.DataFrame(cohort_rows)
    cohort_df.to_csv(out_dir / "top_vs_random_comparison.csv", index=False)

    if len(top_df) > 0 and len(rand_df) > 0:
        ct = np.array([
            [int(top_df["has_detected_script"].sum()), int((~top_df["has_detected_script"]).sum())],
            [int(rand_df["has_detected_script"].sum()), int((~rand_df["has_detected_script"]).sum())],
        ])
        chi2, chi_p, _, _ = stats.chi2_contingency(ct)
        test_rows.append({
            "comparison": f"script_rate: top_copied(>={top_threshold}) vs random_sample",
            "test": "Chi-square",
            "u_stat": float(chi2),
            "p_value": float(chi_p),
            "rank_biserial_r": np.nan,
        })

    tests_df = pd.DataFrame(test_rows)
    tests_df.to_csv(out_dir / "statistical_tests.csv", index=False)

    # 7. Export stratified sample for manual hand-check
    audit_rows = [row for t in TIERS for row in reservoirs[t]]
    rng.shuffle(audit_rows)
    if audit_rows:
        audit_out = out_dir / "audit_sample.csv"
        with audit_out.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(audit_rows[0].keys()))
            writer.writeheader()
            writer.writerows(audit_rows)
        print(f"Wrote {len(audit_rows)} scripts to {audit_out} for manual validation.")

    evaluate_manual_audit(Path(__file__).resolve().parent / "audit_labeled.csv", out_dir)

    # 8. Figures
    plt.rcParams.update({"font.size": 11, "figure.dpi": 200})

    if not ext_df.empty:
        top_ext = ext_df.head(8)
        fig, ax = plt.subplots(figsize=(6.5, 4))
        ax.barh(top_ext["extension"][::-1], top_ext["distinct_skills"][::-1], color="#2b6cb0")
        ax.set_xlabel("Distinct Skills Bundling Extension")
        ax.set_title("Most Common Bundled Script Extensions in GitSkills")
        for i, v in enumerate(top_ext["distinct_skills"][::-1]):
            ax.text(v, i, f" {v:,}", va="center", fontsize=9)
        plt.tight_layout()
        fig.savefig(out_dir / "rq3_script_extensions.png")
        plt.close(fig)

    plot_order = ["no_script", "read_only", "modify_system", "use_network"]
    plot_labels = ["No Script", "Read-Only", "Modify System", "Use Network"]
    plot_data = [skills_df.loc[skills_df["script_category"] == g, "copy_count"].to_numpy() for g in plot_order]
    valid = [(lbl, arr) for lbl, arr in zip(plot_labels, plot_data) if len(arr) > 0]
    if valid:
        fig, ax = plt.subplots(figsize=(7, 4.2))
        ax.boxplot(
            [arr for _, arr in valid],
            tick_labels=[f"{lbl}\n(n={len(arr):,})" for lbl, arr in valid],
            showfliers=False,
            patch_artist=True,
            boxprops={"facecolor": "#90cdf4", "edgecolor": "#2c5282"},
            medianprops={"color": "#c53030", "linewidth": 2},
        )
        ax.set_yscale("log")
        ax.set_ylabel("Copy Count per Distinct Skill (log scale)")
        ax.set_title("Skill Copy Spread by Bundled Script Capability Tier")
        plt.tight_layout()
        fig.savefig(out_dir / "rq3_copy_spread_by_tier.png")
        plt.close(fig)

    bar_df = summary_df[summary_df["group"].isin(plot_order)].set_index("group").reindex(plot_order).dropna(subset=["pct_copied_ge2"])
    if not bar_df.empty:
        fig, ax = plt.subplots(figsize=(6.5, 4))
        colors = ["#a0aec0", "#48bb78", "#ed8936", "#e53e3e"][: len(bar_df)]
        bars = ax.bar(plot_labels[: len(bar_df)], bar_df["pct_copied_ge2"], color=colors)
        ax.set_ylabel("Distinct Skills Copied ≥ 2 Times (%)")
        ax.set_title("Reuse Rate by Script Risk Tier")
        for bar, val in zip(bars, bar_df["pct_copied_ge2"]):
            ax.text(bar.get_x() + bar.get_width() / 2, val + 0.4, f"{val:.1f}%", ha="center", fontsize=10)
        plt.tight_layout()
        fig.savefig(out_dir / "rq3_reuse_rate_by_tier.png")
        plt.close(fig)

    print("\n=== RQ3 Summary ===")
    print(summary_df[["group", "n", "share_of_distinct_skills_pct", "median", "p95", "max", "pct_copied_ge2"]].to_string(index=False))
    print("\n=== Top-Copied vs Random Sample ===")
    print(cohort_df.to_string(index=False))
    print("\n=== Statistical Tests ===")
    print(tests_df.to_string(index=False))
    print(f"\nAll outputs written to: {out_dir}")


if __name__ == "__main__":
    main()