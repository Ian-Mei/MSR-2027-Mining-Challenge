#!/usr/bin/env python3
"""Generate RQ3 figures styled to match the team's maroon/blush slide palette.

Run from the repository root (reads CSVs produced by run.py):
    python3 analysis/rq3_bundled_scripts/plot_figures.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "src"))

from gitskills.paths import results_dir  # noqa: E402

# Team slide palette
PALETTE = {
    "slide_bg": "#FAF8F6",
    "card_bg": "#F3EAE9",
    "maroon": "#881C1C",
    "rose": "#A97575",
    "taupe": "#C7B0AF",
    "text": "#1E1E1E",
    "muted": "#5E5757",
}

plt.rcParams.update({
    "figure.dpi": 300,
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "text.color": PALETTE["text"],
    "axes.labelcolor": PALETTE["text"],
    "xtick.color": PALETTE["muted"],
    "ytick.color": PALETTE["text"],
})


def _clean_horizontal_axes(ax: plt.Axes, bg: str) -> None:
    ax.set_facecolor(bg)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.xaxis.set_visible(False)
    ax.tick_params(axis="y", length=0, pad=10)


def plot_tier_breakdown(summary_df: pd.DataFrame, out_dir: Path, transparent: bool = False) -> None:
    """Horizontal bar chart matching the RQ1b slide style: capability breakdown of scripted skills."""
    bg = "none" if transparent else PALETTE["card_bg"]
    s = summary_df.set_index("group")
    total_scripted = s.loc["any_script", "n"]

    tiers = [
        ("Read-only\n(inspects/parses only)", "read_only", PALETTE["taupe"]),
        ("Modify system\n(writes files / runs cmds)", "modify_system", PALETTE["rose"]),
        ("Use network\n(HTTP / downloads / installs)", "use_network", PALETTE["maroon"]),
    ]
    labels = [t[0] for t in tiers]
    pcts = [s.loc[t[1], "n"] / total_scripted * 100.0 for t in tiers]
    colors = [t[2] for t in tiers]

    fig, ax = plt.subplots(figsize=(6.8, 3.6))
    fig.patch.set_facecolor(bg)
    _clean_horizontal_axes(ax, bg)

    y = np.arange(len(labels))
    bars = ax.barh(y, pcts, height=0.62, color=colors)
    ax.invert_yaxis()  # Read-only at top, Use network (deep maroon) at bottom like RQ1b

    ax.set_yticks(y, labels, fontsize=11)
    ax.set_xlim(0, max(pcts) * 1.28)
    ax.set_title(
        f"Share of {int(total_scripted):,} scripted skills by highest capability tier",
        loc="left",
        fontsize=11.5,
        fontweight="bold",
        color=PALETTE["maroon"],
        pad=14,
    )

    for bar, pct in zip(bars, pcts):
        ax.text(
            bar.get_width() + 1.0,
            bar.get_y() + bar.get_height() / 2,
            f"{pct:.1f}%",
            va="center",
            ha="left",
            fontsize=12,
            fontweight="bold",
            color=PALETTE["text"],
        )

    plt.tight_layout()
    suffix = "_transparent" if transparent else ""
    fig.savefig(out_dir / f"rq3_tier_breakdown{suffix}.png", transparent=transparent)
    plt.close(fig)


PAPER_RC = {
    # Computer Modern to match the LaTeX report; sized to print at its real size (no scaling).
    "font.family": "serif",
    "font.serif": ["cmr10"],
    "mathtext.fontset": "cm",
    "axes.formatter.use_mathtext": True,
    "axes.unicode_minus": False,
    "font.size": 9,
    "text.color": "black",
    "axes.labelcolor": "black",
    "xtick.color": "black",
    "ytick.color": "black",
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6,
    "pdf.fonttype": 42,
}


def plot_tier_breakdown_paper(summary_df: pd.DataFrame, out_dir: Path) -> None:
    """Report version of the tier chart: plain grayscale, labelled axis, no title (the LaTeX caption has it)."""
    s = summary_df.set_index("group")
    total_scripted = s.loc["any_script", "n"]
    tiers = [("Read-only", "read_only"), ("Modify system", "modify_system"), ("Use network", "use_network")]
    labels = [t[0] for t in tiers]
    pcts = [s.loc[t[1], "n"] / total_scripted * 100.0 for t in tiers]

    with plt.rc_context(PAPER_RC):
        fig, ax = plt.subplots(figsize=(4.6, 1.7))
        y = np.arange(len(labels))
        ax.barh(y, pcts, height=0.55, color="0.45", edgecolor="black", linewidth=0.5, zorder=2)
        ax.invert_yaxis()
        ax.set_yticks(y, labels)
        ax.tick_params(axis="y", length=0)
        ax.set_xlim(0, 50)
        ax.set_xticks(range(0, 51, 10))
        ax.set_xlabel(f"Share of scripted skills (%, $n$ = {int(total_scripted):,})")
        ax.grid(axis="x", color="0.85", linewidth=0.5, zorder=0)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for yi, pct in zip(y, pcts):
            ax.text(pct + 0.8, yi, f"{pct:.1f}%", va="center", ha="left", fontsize=8.5)
        fig.tight_layout(pad=0.3)
        fig.savefig(out_dir / "rq3_tier_breakdown_paper.pdf")
        plt.close(fig)


def plot_top_vs_random(cohort_df: pd.DataFrame, out_dir: Path, transparent: bool = False) -> None:
    """Grouped horizontal bar chart comparing Top 1% copied skills vs. 10k random sample."""
    bg = "none" if transparent else PALETTE["card_bg"]
    top_row = cohort_df[cohort_df["cohort"].str.startswith("top_copied")].iloc[0]
    rand_row = cohort_df[cohort_df["cohort"].str.startswith("random_sample")].iloc[0]

    metrics = [
        ("Any script", "pct_with_script"),
        ("Modify system", "pct_modify_system"),
        ("Use network", "pct_use_network"),
        ("Read-only", "pct_read_only"),
    ]
    labels = [m[0] for m in metrics]
    rand_vals = [float(rand_row[m[1]]) for m in metrics]
    top_vals = [float(top_row[m[1]]) for m in metrics]

    fig, ax = plt.subplots(figsize=(6.8, 3.8))
    fig.patch.set_facecolor(bg)
    _clean_horizontal_axes(ax, bg)

    y = np.arange(len(labels))
    h = 0.36
    b_rand = ax.barh(y - h / 2, rand_vals, height=h, color=PALETTE["taupe"], label=f"Random sample (n={int(rand_row['n_skills']):,})")
    b_top = ax.barh(y + h / 2, top_vals, height=h, color=PALETTE["maroon"], label=f"Top 1% copied, ≥17× (n={int(top_row['n_skills']):,})")
    ax.invert_yaxis()

    ax.set_yticks(y, labels, fontsize=11)
    ax.set_xlim(0, max(top_vals) * 1.25)
    ax.set_title(
        "Script bundling rate: Top 1% most-copied vs. random sample",
        loc="left",
        fontsize=11.5,
        fontweight="bold",
        color=PALETTE["maroon"],
        pad=14,
    )

    for bars, weight, color in [(b_rand, "normal", PALETTE["muted"]), (b_top, "bold", PALETTE["text"])]:
        for bar in bars:
            w = bar.get_width()
            ax.text(
                w + 0.35,
                bar.get_y() + bar.get_height() / 2,
                f"{w:.1f}%",
                va="center",
                ha="left",
                fontsize=10.5,
                fontweight=weight,
                color=color,
            )

    ax.legend(frameon=False, loc="lower right", fontsize=9.5)
    plt.tight_layout()
    suffix = "_transparent" if transparent else ""
    fig.savefig(out_dir / f"rq3_top_vs_random{suffix}.png", transparent=transparent)
    plt.close(fig)


def plot_extensions(ext_df: pd.DataFrame, out_dir: Path, transparent: bool = False) -> None:
    """Top bundled script extensions in the same maroon gradient."""
    bg = "none" if transparent else PALETTE["card_bg"]
    top = ext_df.head(6).copy()

    fig, ax = plt.subplots(figsize=(6.4, 3.5))
    fig.patch.set_facecolor(bg)
    _clean_horizontal_axes(ax, bg)

    y = np.arange(len(top))
    colors = [PALETTE["maroon"]] + [PALETTE["rose"]] * 2 + [PALETTE["taupe"]] * (len(top) - 3)
    bars = ax.barh(y, top["distinct_skills"], height=0.62, color=colors[: len(top)])
    ax.invert_yaxis()

    ax.set_yticks(y, top["extension"], fontsize=11)
    ax.set_xlim(0, top["distinct_skills"].max() * 1.25)
    ax.set_title(
        "Distinct skills bundling each script extension",
        loc="left",
        fontsize=11.5,
        fontweight="bold",
        color=PALETTE["maroon"],
        pad=14,
    )

    for bar in bars:
        w = bar.get_width()
        ax.text(
            w + top["distinct_skills"].max() * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{int(w):,}",
            va="center",
            ha="left",
            fontsize=10.5,
            fontweight="bold",
            color=PALETTE["text"],
        )

    plt.tight_layout()
    suffix = "_transparent" if transparent else ""
    fig.savefig(out_dir / f"rq3_script_extensions{suffix}.png", transparent=transparent)
    plt.close(fig)


def main() -> None:
    out_dir = results_dir("rq3_bundled_scripts")
    summary_df = pd.read_csv(out_dir / "copy_spread_summary.csv")
    cohort_df = pd.read_csv(out_dir / "top_vs_random_comparison.csv")
    ext_df = pd.read_csv(out_dir / "scripts_by_extension.csv")

    for transparent in (False, True):
        plot_tier_breakdown(summary_df, out_dir, transparent=transparent)
        plot_top_vs_random(cohort_df, out_dir, transparent=transparent)
        plot_extensions(ext_df, out_dir, transparent=transparent)
    plot_tier_breakdown_paper(summary_df, out_dir)  # report figure (copied to paper/figures/)

    print(f"Saved themed figures to {out_dir}")


if __name__ == "__main__":
    main()