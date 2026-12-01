"""Step 6 charts: pain-point ranking, key driver matrix, trends, brand heatmap, journey.

Input : outputs/tables/*.csv written by 06_tagging.py and 10_key_drivers.py
Output: outputs/figures/fig07..fig11*.png
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from matplotlib.colors import LinearSegmentedColormap

from config import OUT_TAB
from plot_style import (apply_style, titles, save, CATEGORY_ORDER, CATEGORY_COLORS, INK, INK_2, GRID,
                        BLUE_RAMP, place_labels)
import textwrap
from themes import SHORT

apply_style()
prev = pd.read_csv(OUT_TAB / "theme_prevalence.csv")
kd = pd.read_csv(OUT_TAB / "key_drivers.csv")
trend = pd.read_csv(OUT_TAB / "pain_trend_by_year.csv")
brand = pd.read_csv(OUT_TAB / "pain_by_brand.csv")
journey = pd.read_csv(OUT_TAB / "journey_stages.csv")


def fig07_top_pain_points(k=7):
    fig, axes = plt.subplots(3, 1, figsize=(10, 10.5), sharex=True)
    for ax, cat in zip(axes, CATEGORY_ORDER):
        p = (prev[(prev.analysis_category == cat) & (prev.polarity == "pain")]
             .sort_values("pct_of_base", ascending=False).head(k).iloc[::-1])
        y = np.arange(len(p))
        ax.barh(y, p["pct_of_base"], height=0.62, color=CATEGORY_COLORS[cat])
        for yi, v in zip(y, p["pct_of_base"]):
            ax.text(v + 0.8, yi, f"{v:.0f}%", va="center", fontsize=9, color=INK)
        ax.set_yticks(y, [SHORT[t] for t in p["theme_id"]])
        ax.set_title(f"{cat}  ({int(p['base_reviews'].iloc[0]):,} negative reviews)", loc="left",
                     fontsize=11.5, fontweight="bold", color=INK)
        ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True)
    axes[-1].xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    axes[-1].set_xlim(0, 72)
    axes[-1].set_xlabel("Share of 1–2★ reviews that mention the problem")
    fig.subplots_adjust(hspace=0.35)
    titles(fig, "What goes wrong: the top complaints in each category",
           "Share of negative (1–2★) reviews mentioning each pain point; a review can mention several")
    save(fig, "fig07_top_pain_points")


def fig08_key_driver_matrix(n_labels=6):
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.8), sharey=True)
    for ax, cat in zip(axes, CATEGORY_ORDER):
        k = kd[(kd.analysis_category == cat) & (kd.polarity == "pain")].copy()
        ax.scatter(k["prevalence_all_pct"], k["ame_pp"], s=55, color=CATEGORY_COLORS[cat],
                   edgecolor="white", linewidth=1.5, zorder=3)
        ax.vlines(k["prevalence_all_pct"], k["ame_ci_low_pp"], k["ame_ci_high_pp"], color=CATEGORY_COLORS[cat],
                  linewidth=1, alpha=0.6, zorder=2)
        ax.set_xscale("log")
        ax.set_xlim(0.15, 60)
        ax.xaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"{v:g}%"))
        ax.set_xticks([0.3, 1, 3, 10, 30])
        ax.axhline(0, color=GRID, linewidth=0.8)
        ax.grid(axis="x", visible=True)
        ax.set_title(cat, loc="left", fontsize=11.5, fontweight="bold", color=INK)
        ax.set_xlabel("How common: % of all reviews mentioning it (log scale)")
    axes[0].set_ylabel("How damaging: change in chance of a 1–2★ review\n(percentage points, with 95% CI)")
    axes[0].set_ylim(-8, 52)
    fig.subplots_adjust(wspace=0.12)
    for ax, cat in zip(axes, CATEGORY_ORDER):           # label after the layout is final
        top = kd[(kd.analysis_category == cat) & (kd.polarity == "pain")].sort_values(
            "importance", ascending=False).head(n_labels)
        place_labels(ax, top["prevalence_all_pct"].to_numpy(), top["ame_pp"].to_numpy(),
                     [SHORT[t] for t in top["theme_id"]])
    titles(fig, "Key drivers: top-right problems are both common and damaging",
           "Average marginal effect from one logistic regression per category (all themes + review length). "
           "Labels = top 6 by effect × reach.")
    save(fig, "fig08_key_driver_matrix")


def fig09_trend_stories():
    from config import DATA_PROCESSED
    tags = pd.read_parquet(DATA_PROCESSED / "review_themes.parquet", columns=["review_id", "safety_concern"])
    r = pd.read_parquet(DATA_PROCESSED / "reviews_clean.parquet",
                        columns=["review_id", "analysis_category", "brand", "year", "star_sentiment"])
    d = r.merge(tags, on="review_id")
    neg = d[(d.analysis_category == "Flea & Tick") & (d.star_sentiment == "negative")]
    a = (neg.assign(group=np.where(neg.brand == "Seresto", "Seresto", "Other 9 flea & tick brands"))
         .groupby(["year", "group"])["safety_concern"].mean().mul(100).unstack())
    a.round(2).to_csv(OUT_TAB / "trend_seresto_safety.csv")
    b = (trend[(trend.analysis_category == "Dog Food") & trend.theme_id.isin(["price_value", "returns_service"])]
         .pivot(index="year", columns="theme_id", values="pct_of_negative"))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    years = a.index.to_numpy()
    ax1.plot(years, a["Seresto"], color=CATEGORY_COLORS["Flea & Tick"], linewidth=2, marker="o", markersize=7)
    ax1.plot(years, a["Other 9 flea & tick brands"], color="#9e9e9e", linewidth=2, marker="o", markersize=7)
    ax1.text(2023.1, a["Seresto"].iloc[-1], "Seresto", va="center", fontsize=9.5, color=INK)
    ax1.text(2023.1, a["Other 9 flea & tick brands"].iloc[-1], "Other 9 brands", va="center", fontsize=9.5, color=INK)
    ax1.annotate("Mar 2021: news report on\nEPA incident data for Seresto", xy=(2021, a.loc[2021, "Seresto"]),
                 xytext=(2021.25, 12.9), fontsize=8.8, color=INK_2, va="center",
                 arrowprops={"arrowstyle": "-", "color": INK_2, "linewidth": 0.8, "shrinkB": 5})
    ax1.set_title("Flea & tick: negative reviews citing a safety scare", loc="left", fontsize=11, fontweight="bold")
    ax2.plot(b.index, b["price_value"], color="#257de0", linewidth=2, marker="o", markersize=7)
    ax2.plot(b.index, b["returns_service"], color="#0e3d7e", linewidth=2, marker="o", markersize=7)
    ax2.text(2023.1, b["price_value"].iloc[-1], "Too expensive", va="center", fontsize=9.5, color=INK)
    ax2.text(2023.1, b["returns_service"].iloc[-1], "Can't return", va="center", fontsize=9.5, color=INK)
    ax2.set_title("Dog food: negative reviews citing price or returns", loc="left", fontsize=11, fontweight="bold")
    for ax in (ax1, ax2):
        ax.set_xticks(range(2019, 2024), ["2019", "2020", "2021", "2022", "2023*"])
        ax.set_xlim(2018.8, 2024.0)
        ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
        ax.set_ylim(0, 14)
    fig.subplots_adjust(wspace=0.28)
    titles(fig, "Two shifts over time: a safety scare for Seresto, and rising price friction for dog food",
           "Share of each year's negative (1–2★) reviews mentioning the theme. *2023 covers Jan–Sep only.")
    save(fig, "fig09_trend_stories")


def fig10_brand_heatmap(k=6):
    cmap = LinearSegmentedColormap.from_list("blue", BLUE_RAMP)
    fig, axes = plt.subplots(3, 1, figsize=(11, 15))
    for ax, cat in zip(axes, CATEGORY_ORDER):
        top = (prev[(prev.analysis_category == cat) & (prev.polarity == "pain")]
               .sort_values("pct_of_base", ascending=False).head(k)["theme_id"].tolist())
        b = brand[(brand.analysis_category == cat) & brand.theme_id.isin(top)]
        m = b.pivot(index="brand", columns="theme_id", values="pct_of_negative")[top]
        m = m.loc[m[top[0]].sort_values(ascending=False).index]
        vmax = np.nanpercentile(m.to_numpy(), 97)
        ax.imshow(m.to_numpy(), cmap=cmap, vmin=0, vmax=vmax, aspect="auto")
        for i in range(m.shape[0]):
            for j in range(m.shape[1]):
                v = m.iat[i, j]
                ax.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=9,
                        color="white" if v > vmax * 0.55 else INK)
        ax.set_xticks(range(len(top)), [textwrap.fill(SHORT[t], 14) for t in top], fontsize=9)
        ax.set_yticks(range(len(m)), m.index, fontsize=9.5)
        ax.tick_params(axis="x", labeltop=True, labelbottom=False)
        ax.grid(False)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title(cat, loc="left", fontsize=11.5, fontweight="bold", color=INK, pad=42)
    fig.subplots_adjust(hspace=0.42)
    titles(fig, "Each brand has its own weak spot",
           "% of each brand's negative (1–2★) reviews mentioning the category's top complaints "
           "(darker = more common)")
    save(fig, "fig10_brand_heatmap")


def fig11_journey():
    stages = ["1 Before purchase", "2 Delivery", "3 First use", "4 Long-term"]
    names = ["Before purchase\n(price, listing)", "Delivery & service\n(damage, missing,\nreturns)",
             "First use\n(performance,\npet reaction)", "Long-term\n(formula change,\nwear-off, safety)"]
    fig, ax = plt.subplots(figsize=(10, 5))
    width, gap = 0.25, 0.02
    for i, cat in enumerate(CATEGORY_ORDER):
        j = journey[journey.analysis_category == cat].set_index("journey_stage").reindex(stages)
        x = np.arange(len(stages)) + (i - 1) * (width + gap)
        bars = ax.bar(x, j["pct_of_negative"], width=width, color=CATEGORY_COLORS[cat], label=cat)
        b = bars[2]
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.2, f"{b.get_height():.0f}%",
                ha="center", fontsize=9, color=INK)
    ax.set_xticks(range(len(stages)), names, fontsize=9.5)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_ylim(0, 90)
    ax.legend(loc="upper left")
    titles(fig, "Most complaints start at first use, not at checkout or delivery",
           "Share of negative (1–2★) reviews with at least one pain point in each stage of the purchase journey")
    save(fig, "fig11_journey_stages")


if __name__ == "__main__":
    fig07_top_pain_points()
    fig08_key_driver_matrix()
    fig09_trend_stories()
    fig10_brand_heatmap()
    fig11_journey()
