"""Charts for the README. Static PNGs on a light background."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .evaluate import Results  # noqa: E402
from .simulate import T, featured_pair  # noqa: E402

BLUE, ORANGE = "#257de0", "#f47230"
INK, MUTED, GRID = "#191919", "#666666", "#e5e5e5"


def _style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def same_gforce_chart(path: Path) -> None:
    a, b = featured_pair(has_sensor=True)
    fig, axes = plt.subplots(3, 2, figsize=(10, 7.2), sharex=True, sharey="row")
    titles = ["Event A: a car cut in, the driver braked to avoid it",
              "Event B: the driver was following too closely"]
    rows = [("speed_mph", "Speed (mph)", (35, 60)),
            ("decel_g", "Braking (g)", (-0.1, 0.65)),
            ("headway_s", "Gap to vehicle ahead (s)", (0, 6))]
    for col, (ev, color) in enumerate([(a, BLUE), (b, ORANGE)]):
        for row, (field, label, ylim) in enumerate(rows):
            ax = axes[row, col]
            _style(ax)
            ax.plot(T, getattr(ev, field), color=color, linewidth=2)
            ax.axvline(0, color=MUTED, linewidth=0.8, linestyle=":")
            ax.set_ylim(*ylim)
            if col == 0:
                ax.set_ylabel(label, color=INK, fontsize=10)
            if row == 0:
                ax.set_title(titles[col], color=INK, fontsize=11, loc="left")
            if field == "decel_g":
                ax.annotate(f"peak {ev.decel_g.max():.2f} g", xy=(0.6, ev.decel_g.max()),
                            xytext=(1.4, 0.58), color=INK, fontsize=9)
            if field == "headway_s":
                ax.axhline(2.0, color=MUTED, linewidth=0.8, linestyle="--")
        axes[2, col].set_xlabel("Seconds from the dashcam trigger", color=INK, fontsize=10)
    axes[2, 0].text(-14.5, 2.15, "2 s", color=MUTED, fontsize=8)
    fig.suptitle("Same speed, same g-force. Only the gap before braking differs, "
                 "and only the video shows why.", color=INK, fontsize=12, x=0.02, ha="left")
    fig.text(0.02, 0.005, "Simulated data", color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.02, 1, 0.96))
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


def misses_chart(res: Results, path: Path) -> None:
    m = res.misses.sort_values("threshold_missed")
    labels = list(m.index)
    y = range(len(labels))
    h = 0.38
    fig, ax = plt.subplots(figsize=(9, 4.6))
    _style(ax)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.grid(axis="y", visible=False)
    ax.barh([i + h / 2 + 0.02 for i in y], m["threshold_missed"], height=h, color=BLUE,
            label=f"Threshold", edgecolor="white", linewidth=1)
    ax.barh([i - h / 2 - 0.02 for i in y], m["model_missed"], height=h, color=ORANGE,
            label="Model", edgecolor="white", linewidth=1)
    for i, (t, mo) in enumerate(zip(m["threshold_missed"], m["model_missed"])):
        ax.text(t + 1.5, i + h / 2 + 0.02, str(t), va="center", color=INK, fontsize=9)
        ax.text(mo + 1.5, i - h / 2 - 0.02, str(mo), va="center", color=INK, fontsize=9)
    ax.set_yticks(list(y), labels, color=INK, fontsize=9)
    ax.set_xlabel("Events the reviewer flagged that were left in Review Later", color=INK, fontsize=10)
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    ax.set_title("What each method missed, at the same number of Review First slots",
                 color=INK, fontsize=12, loc="left")
    fig.text(0.01, 0.01, "Simulated data, held-out drivers", color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)
