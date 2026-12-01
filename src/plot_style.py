"""One shared chart style so every figure in the project looks like one system.

Colours follow the entity, never its rank: Dog Food is always blue, Cat Litter
always orange, Flea & Tick always aqua (a colour-blind-safe trio, validated).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config import OUT_FIG

CATEGORY_ORDER = ["Dog Food", "Cat Litter", "Flea & Tick"]
CATEGORY_COLORS = {"Dog Food": "#257de0", "Cat Litter": "#f47230", "Flea & Tick": "#00b894"}
INK = "#191919"          # titles, values
INK_2 = "#666666"        # axis ticks, subtitles, legends
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
NEGATIVE = "#ec4647"     # used only where colour means "bad" vs "good"
POSITIVE = "#257de0"
NEUTRAL = "#bdbdbd"

SOURCE = ("Source: Amazon Reviews 2023 (Hou et al., 2024), Pet Supplies. Verified purchases, "
          "Jan 2019 – Sep 2023, top 10 brands per category.")


def apply_style():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"],
        "font.size": 10,
        "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
        "axes.labelcolor": INK_2, "axes.titlecolor": INK,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "xtick.color": INK_2, "ytick.color": INK_2,
        "xtick.major.size": 0, "ytick.major.size": 0,
        "legend.frameon": False, "legend.fontsize": 9.5,
        "figure.facecolor": "white", "axes.facecolor": "white",
        "savefig.dpi": 200, "savefig.bbox": "tight", "savefig.pad_inches": 0.25,
    })


def titles(fig, title, subtitle=None, source=SOURCE):
    """Left-aligned headline (the finding), subtitle (what is plotted), source line."""
    extra = subtitle.count("\n") if subtitle else 0       # push the title up for 2-line subtitles
    fig.text(0.01, 1.0 + 0.032 * extra, title, ha="left", va="bottom", fontsize=14,
             fontweight="bold", color=INK)
    if subtitle:
        fig.text(0.01, 0.965, subtitle, ha="left", va="bottom", fontsize=10.5, color=INK_2)
    if source:
        fig.text(0.01, -0.04, source, ha="left", va="top", fontsize=8, color=INK_2)


def save(fig, name):
    path = OUT_FIG / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    print(f"saved {path.relative_to(OUT_FIG.parents[1])}")

# Sequential blue ramp (light -> dark) for heatmaps
BLUE_RAMP = ["#eef5fe", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]


def place_labels(ax, xs, ys, labels, dx=6, fontsize=8.8, max_tries=30):
    """Label points without overlaps: try the natural spot first, then nudge up/down
    in small steps; a thin leader line connects nudged labels to their point.
    Collisions are checked on the text box only (the leader line is drawn afterwards)."""
    import numpy as np
    fig = ax.figure
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    placed = []
    for i in np.argsort(-np.asarray(ys, dtype=float)):
        for k in range(max_tries):
            step = (k + 1) // 2
            dy = 0 if k == 0 else (1 if k % 2 else -1) * step * (fontsize + 1.5)
            t = ax.annotate(labels[i], (xs[i], ys[i]), xytext=(dx, dy), textcoords="offset points",
                            fontsize=fontsize, color=INK, va="center")
            bb = t.get_window_extent(renderer=renderer).expanded(1.03, 1.15)
            if not any(bb.overlaps(p) for p in placed):
                placed.append(bb)
                if dy != 0:
                    ax.annotate("", xy=(xs[i], ys[i]), xytext=(dx - 1, dy), textcoords="offset points",
                                arrowprops={"arrowstyle": "-", "color": "#b5b5b5", "linewidth": 0.6,
                                            "shrinkA": 0, "shrinkB": 3})
                break
            t.remove()
        else:
            print(f"  could not place label: {labels[i]}")
