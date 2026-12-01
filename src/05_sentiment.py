"""Step 4 - Lexicon sentiment (VADER) versus star ratings.

Question: does a ready-made sentiment model agree with what the customer said
with their stars? Where it disagrees, why?

Main definition used in the rest of the project (more robust, easy to explain):
    1-2 stars = negative, 3 = neutral, 4-5 = positive.
VADER is used as a cross-check and to learn where word-list models fail.

Input : data/processed/reviews_clean.parquet
Output: data/processed/sentiment.parquet            (review_id, vader_compound, vader_label)
        outputs/tables/sentiment_*.csv
        outputs/samples/vader_disagreements.csv     (reviews to read by hand)
        outputs/figures/fig06_vader_vs_stars.png
"""
import multiprocessing as mp
import re

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import nltk
from nltk.sentiment import SentimentIntensityAnalyzer

from config import DATA_PROCESSED, OUT_TAB, OUT_SAMPLES
from plot_style import apply_style, titles, save, CATEGORY_ORDER, INK, INK_2, NEGATIVE, POSITIVE, NEUTRAL

AUTO_TITLE_RE = re.compile(r"^(one|two|three|four|five) stars?$", re.I)  # Amazon's default titles
_sia = None


def get_analyzer():
    try:
        return SentimentIntensityAnalyzer()
    except LookupError:                      # first run on a new computer
        nltk.download("vader_lexicon", quiet=True)
        return SentimentIntensityAnalyzer()


def _init_worker():
    global _sia
    _sia = get_analyzer()


def _score(text):
    return _sia.polarity_scores(text)["compound"]


def vader_label(c):
    # Thresholds recommended by the VADER authors (Hutto & Gilbert, 2014).
    return np.where(c >= 0.05, "positive", np.where(c <= -0.05, "negative", "neutral"))


def main():
    df = pd.read_parquet(DATA_PROCESSED / "reviews_clean.parquet",
                         columns=["review_id", "rating", "star_sentiment", "analysis_category",
                                  "brand", "title", "text"])
    auto = df["title"].fillna("").str.strip().str.match(AUTO_TITLE_RE)
    print(f"Auto-generated titles ('Five Stars' etc.) excluded from scoring: {auto.mean():.1%}")
    to_score = np.where(auto | (df["title"].fillna("") == ""), df["text"],
                        df["title"].fillna("") + ". " + df["text"])

    with mp.Pool(processes=4, initializer=_init_worker) as pool:
        compound = pool.map(_score, to_score, chunksize=2000)
    df["vader_compound"] = np.round(compound, 4)
    df["vader_label"] = vader_label(df["vader_compound"])
    df[["review_id", "vader_compound", "vader_label"]].to_parquet(
        DATA_PROCESSED / "sentiment.parquet", index=False)

    # 1) Agreement between the two labels
    df["agree"] = df["star_sentiment"] == df["vader_label"]
    order = ["negative", "neutral", "positive"]
    confusion = pd.crosstab(df["rating"], df["vader_label"], normalize="index")[order] * 100
    confusion.round(1).to_csv(OUT_TAB / "sentiment_vader_by_star.csv")
    by_cat = (df.groupby("analysis_category")
              .apply(lambda g: pd.Series({
                  "reviews": len(g),
                  "agreement_pct": g["agree"].mean() * 100,
                  "neg_reviews_vader_positive_pct": (g.loc[g["rating"] <= 2, "vader_label"] == "positive").mean() * 100,
                  "pos_reviews_vader_negative_pct": (g.loc[g["rating"] >= 4, "vader_label"] == "negative").mean() * 100,
                  "spearman_rho": g["vader_compound"].corr(g["rating"], method="spearman"),
              }), include_groups=False).reindex(CATEGORY_ORDER))
    by_cat.round(3).to_csv(OUT_TAB / "sentiment_agreement_by_category.csv")
    overall = df["agree"].mean() * 100
    print(f"\nOverall agreement (3 classes): {overall:.1f}%")
    print(f"Spearman correlation compound vs stars: {df['vader_compound'].corr(df['rating'], method='spearman'):.3f}")
    print("\nVADER label by star rating (% of row):\n" + confusion.round(1).to_string())
    print("\nBy category:\n" + by_cat.round(2).to_string())

    # 2) Disagreements to read by hand: confident VADER scores that contradict the stars
    neg_but_pos = df[(df["rating"] == 1) & (df["vader_compound"] >= 0.6)]
    pos_but_neg = df[(df["rating"] == 5) & (df["vader_compound"] <= -0.4)]
    sample = pd.concat([
        neg_but_pos.sample(30, random_state=42).assign(case="1-star, VADER positive"),
        pos_but_neg.sample(30, random_state=42).assign(case="5-star, VADER negative"),
    ])[["case", "review_id", "analysis_category", "brand", "rating", "vader_compound", "title", "text"]]
    sample.to_csv(OUT_SAMPLES / "vader_disagreements.csv", index=False)
    print(f"\n1-star reviews with compound >= 0.6: {len(neg_but_pos):,}; "
          f"5-star reviews with compound <= -0.4: {len(pos_but_neg):,}")

    # 3) Figure: how VADER labels reviews at each star level
    apply_style()
    fig, ax = plt.subplots(figsize=(10, 4.6))
    colors = {"negative": NEGATIVE, "neutral": NEUTRAL, "positive": POSITIVE}
    left = np.zeros(5)
    y = np.arange(5)
    for lab in order:
        vals = confusion[lab].to_numpy()
        ax.barh(y, vals, left=left, height=0.62, color=colors[lab], label=f"VADER: {lab}",
                edgecolor="white", linewidth=2)
        for yi, (l, v) in enumerate(zip(left, vals)):
            if v >= 7:
                ax.text(l + v / 2, yi, f"{v:.0f}%", ha="center", va="center", fontsize=9.5,
                        color="white" if lab != "neutral" else INK)
        left += vals
    ax.set_yticks(y, [f"{s}★ reviews" for s in range(1, 6)])
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_xlim(0, 100)
    ax.grid(axis="y", visible=False); ax.grid(axis="x", visible=True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=3)
    one_star_pos = confusion.loc[1, "positive"]
    titles(fig, f"A word-list model calls {one_star_pos:.0f}% of 1★ reviews positive",
           f"How VADER labels reviews at each star rating. Overall it agrees with the stars on "
           f"{overall:.0f}% of reviews.")
    save(fig, "fig06_vader_vs_stars")


if __name__ == "__main__":
    main()
