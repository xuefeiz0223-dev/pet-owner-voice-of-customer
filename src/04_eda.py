"""Step 3 - Exploratory analysis: what does the review data look like?

Every chart also writes its numbers to outputs/tables/ (the 'table view' of the
chart), so values are readable without the picture.

Input : data/processed/reviews_clean.parquet
Output: outputs/figures/fig01..fig05*.png, outputs/tables/eda_*.csv
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

from config import DATA_PROCESSED, OUT_TAB
from plot_style import (apply_style, titles, save, CATEGORY_ORDER, CATEGORY_COLORS,
                        INK, INK_2)

apply_style()
COLS = ["review_id", "parent_asin", "user_id", "rating", "analysis_category", "brand",
        "year_month", "n_words", "price"]
df = pd.read_parquet(DATA_PROCESSED / "reviews_clean.parquet", columns=COLS)
df["analysis_category"] = pd.Categorical(df["analysis_category"], CATEGORY_ORDER, ordered=True)


def fig01_rating_distribution():
    share = (pd.crosstab(df["analysis_category"], df["rating"], normalize="index") * 100).round(1)
    share.to_csv(OUT_TAB / "eda_rating_distribution.csv")
    fig, ax = plt.subplots(figsize=(10, 5.2))
    width, gap = 0.26, 0.02
    for i, cat in enumerate(CATEGORY_ORDER):
        x = np.arange(1, 6) + (i - 1) * (width + gap)
        bars = ax.bar(x, share.loc[cat], width=width, color=CATEGORY_COLORS[cat], label=cat)
        for star in (1, 5):                       # label only the two ends of the scale
            b = bars[star - 1]
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1, f"{b.get_height():.0f}%",
                    ha="center", va="bottom", fontsize=9, color=INK)
    ax.set_xticks(range(1, 6), [f"{s}★" for s in range(1, 6)])
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_ylim(0, 80)
    ax.legend(loc="upper left")
    titles(fig, "Flea & tick buyers leave 1★ reviews 2–2.5x as often as dog food or litter buyers",
           "Share of reviews at each star rating, by category")
    save(fig, "fig01_rating_distribution")


def fig02_monthly_volume():
    m = (df.groupby(["year_month", "analysis_category"], observed=True).size()
         .unstack().reindex(columns=CATEGORY_ORDER))
    m = m.loc[m.index < "2023-09"]                 # Sep 2023 has only a few days of data
    m.to_csv(OUT_TAB / "eda_monthly_volume.csv")
    x = pd.to_datetime(m.index)
    fig, ax = plt.subplots(figsize=(10, 5.2))
    for year in range(2019, 2024):              # shade June-August: flea season
        ax.axvspan(pd.Timestamp(f"{year}-06-01"), pd.Timestamp(f"{year}-08-31"),
                   color="#f2f2f2", zorder=0, linewidth=0)
    ax.text(pd.Timestamp("2019-07-15"), 3550, "Jun–Aug", ha="center", fontsize=8.5, color=INK_2)
    for cat in CATEGORY_ORDER:
        ax.plot(x, m[cat], color=CATEGORY_COLORS[cat], linewidth=2, label=cat)
    ax.set_ylabel("Reviews per month")
    ax.set_ylim(0, 3800)
    ax.set_xlim(x[0], x[-1] + pd.Timedelta(days=20))
    ax.legend(loc="upper right", ncol=3)
    ax.text(pd.Timestamp("2023-08-20"), 2750,
            "Volume thins out after Mar 2023, most\nlikely because of when the data was\n"
            "collected; later trend charts use shares.", ha="right", va="center",
            fontsize=8.5, color=INK_2)
    titles(fig, "Flea & tick reviews spike every summer, in step with flea season",
           "Reviews per month, Jan 2019 – Aug 2023 (shaded = June–August)")
    save(fig, "fig02_monthly_volume")


def fig03_brand_ratings():
    b = (df.groupby(["analysis_category", "brand"], observed=True)
         .agg(reviews=("rating", "size"), avg_rating=("rating", "mean"),
              pct_1_2_star=("rating", lambda s: (s <= 2).mean() * 100))
         .reset_index())
    b.round(3).to_csv(OUT_TAB / "eda_brand_summary.csv", index=False)
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.6), sharex=True)
    for ax, cat in zip(axes, CATEGORY_ORDER):
        g = b[b["analysis_category"] == cat].sort_values("avg_rating")
        y = np.arange(len(g))
        cat_avg = df.loc[df["analysis_category"] == cat, "rating"].mean()
        ax.hlines(y, 1, g["avg_rating"], color="#e7e7e7", linewidth=1)
        ax.scatter(g["avg_rating"], y, s=60, color=CATEGORY_COLORS[cat], zorder=3,
                   edgecolor="white", linewidth=1.5)
        ax.axvline(cat_avg, color=INK_2, linewidth=0.8)
        ax.text(cat_avg, -1.0, f"category avg {cat_avg:.2f}", fontsize=8.5,
                color=INK_2, ha="center", va="center",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
        ax.set_ylim(-1.5, len(g) - 0.5)
        ax.set_yticks(y, [f"{n}  ({r / 1000:.1f}K)" for n, r in zip(g["brand"], g["reviews"])])
        ax.set_title(cat, loc="left", fontsize=11.5, fontweight="bold", color=INK)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", visible=True)
        ax.set_xlim(2.4, 4.6)
        ax.set_xlabel("Average star rating")
    fig.subplots_adjust(wspace=0.8)
    titles(fig, "Within litter and flea & tick, brand ratings differ by almost a full star",
           "Average rating per brand (number of reviews in brackets); grey line = category average")
    save(fig, "fig03_brand_ratings")


def fig04_price_ranges():
    prod = df.drop_duplicates("parent_asin")
    stats = (prod.groupby("analysis_category", observed=True)["price"]
             .agg(products="size", with_price="count", p10=lambda s: s.quantile(.1),
                  median="median", p90=lambda s: s.quantile(.9)))
    stats["pct_with_price"] = stats["with_price"] / stats["products"]
    stats.round(2).to_csv(OUT_TAB / "eda_price_summary.csv")
    fig, ax = plt.subplots(figsize=(10, 4.6))
    data = [prod.loc[(prod["analysis_category"] == c) & prod["price"].notna(), "price"]
            for c in CATEGORY_ORDER]
    bp = ax.boxplot(data, vert=False, widths=0.5, patch_artist=True, showfliers=False,
                    medianprops={"color": INK, "linewidth": 1.5},
                    whiskerprops={"color": INK_2}, capprops={"color": INK_2})
    for patch, c in zip(bp["boxes"], CATEGORY_ORDER):
        patch.set_facecolor(CATEGORY_COLORS[c]); patch.set_alpha(0.35); patch.set_edgecolor(CATEGORY_COLORS[c])
    for i, c in enumerate(CATEGORY_ORDER, 1):
        s = stats.loc[c]
        ax.text(s["median"], i - 0.33, f"median ${s['median']:.0f}", ha="center", va="bottom",
                fontsize=9, color=INK)
    ax.set_yticks(range(1, 4), [f"{c}\n{stats.loc[c, 'with_price']:.0f} of {stats.loc[c, 'products']:.0f} "
                                f"products priced" for c in CATEGORY_ORDER])
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax.set_xticks([5, 10, 20, 50, 100, 200])
    ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True)
    ax.set_xlabel("Listed price per product (log scale; boxes = middle 50%, whiskers = 1.5 IQR)")
    titles(fig, "Dog food listings cost the most (median $42); many listings have no price",
           "Listed price of each product in the selected brands. Pack sizes differ, so this is a price "
           "range, not a unit price.")
    save(fig, "fig04_price_ranges")


def fig05_length_by_star():
    q = df.groupby("rating")["n_words"].quantile([.25, .5, .75]).unstack()
    q.columns = ["p25", "median", "p75"]
    q.to_csv(OUT_TAB / "eda_length_by_star.csv")
    fig, ax = plt.subplots(figsize=(10, 4.8))
    x = np.arange(1, 6)
    ax.bar(x, q["median"], width=0.45, color="#257de0")
    ax.vlines(x, q["p25"], q["p75"], color=INK_2, linewidth=1.2)
    for xi, (p25, med, p75) in zip(x, q.itertuples(index=False)):
        ax.text(xi + 0.27, med, f"{med:.0f}", va="center", fontsize=9.5, color=INK)
    ax.set_xticks(x, [f"{s}★" for s in x])
    ax.set_ylabel("Words per review")
    titles(fig, "Unhappy buyers write about twice as much as happy ones",
           "Median words per review by star rating (bar); grey line = middle 50% of reviews")
    save(fig, "fig05_review_length_by_star")


def data_quality_checks():
    u = df["user_id"].value_counts()
    prod = df.groupby("parent_asin")["rating"].agg(n="size", five=lambda s: (s == 5).mean())
    checks = pd.DataFrame([
        ("Reviews in final dataset", len(df)),
        ("Unique reviewers", df["user_id"].nunique()),
        ("Reviewers with 10+ reviews", int((u >= 10).sum())),
        ("Most reviews written by one reviewer", int(u.max())),
        ("Products with 50+ reviews", int((prod["n"] >= 50).sum())),
        ("...of which 95%+ are 5-star (possible fake-review pattern)",
         int(((prod["n"] >= 50) & (prod["five"] >= .95)).sum())),
        ("Share of reviews with 3 words or fewer (%)", round((df["n_words"] <= 3).mean() * 100, 1)),
    ], columns=["check", "value"])
    checks.to_csv(OUT_TAB / "eda_data_quality_checks.csv", index=False)
    print(checks.to_string(index=False))


if __name__ == "__main__":
    fig01_rating_distribution()
    fig02_monthly_volume()
    fig03_brand_ratings()
    fig04_price_ranges()
    fig05_length_by_star()
    data_quality_checks()
