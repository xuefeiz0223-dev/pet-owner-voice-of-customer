"""Step 7a - Export tidy tables for the Tableau Public dashboard.

Two layers:
1. Pre-aggregated tables (easiest to build with; percentages are re-computed in Tableau
   as SUM([Mentions]) / SUM([Base Reviews]) so they stay correct under any filter):
     brand_overview.csv, theme_by_brand.csv, theme_trend.csv, key_drivers.csv, codebook.csv
2. Review-level star schema for free exploration (no review text is exported):
     reviews.csv  --review_id-->  review_themes.csv  --theme_id-->  codebook.csv
     reviews.csv  --parent_asin-->  products.csv

Output: outputs/tableau/*.csv
"""
import pandas as pd

from config import DATA_PROCESSED, OUT_TAB, OUT_TABLEAU
from themes import THEMES, SHORT, codebook_table, compile_theme

CATS = ["Dog Food", "Cat Litter", "Flea & Tick"]


def main():
    r = pd.read_parquet(DATA_PROCESSED / "reviews_clean.parquet")
    s = pd.read_parquet(DATA_PROCESSED / "sentiment.parquet")
    tags = pd.read_parquet(DATA_PROCESSED / "review_themes.parquet")
    r = r.merge(s, on="review_id", how="left")
    ids = [t["id"] for t in THEMES]

    # --- review-level star schema -------------------------------------------------
    reviews = r[["review_id", "parent_asin", "analysis_category", "species", "brand", "review_date",
                 "year", "rating", "star_sentiment", "vader_compound", "vader_label", "n_words",
                 "helpful_vote"]].rename(columns={"analysis_category": "category"})
    reviews.to_csv(OUT_TABLEAU / "reviews.csv", index=False)
    long = tags.melt(id_vars="review_id", value_vars=ids, var_name="theme_id", value_name="tagged")
    long[long["tagged"]][["review_id", "theme_id"]].to_csv(OUT_TABLEAU / "review_themes.csv", index=False)
    products = (r.drop_duplicates("parent_asin")[["parent_asin", "analysis_category", "brand", "product_title",
                                                  "price"]]
                .rename(columns={"analysis_category": "category"}))
    products["product_title"] = (products["product_title"].fillna("").str.replace(r"\s+", " ", regex=True)
                                 .str.slice(0, 90))
    products.to_csv(OUT_TABLEAU / "products.csv", index=False)
    codebook_table().to_csv(OUT_TABLEAU / "codebook.csv", index=False)

    # --- pre-aggregated tables ----------------------------------------------------
    d = r[["review_id", "analysis_category", "brand", "year", "rating", "star_sentiment", "parent_asin",
           "price"]].merge(tags, on="review_id")
    ov = (d.groupby(["analysis_category", "brand"])
          .agg(reviews=("review_id", "size"), avg_rating=("rating", "mean"), stars_total=("rating", "sum"),
               negative_reviews=("star_sentiment", lambda x: (x == "negative").sum()),
               positive_reviews=("star_sentiment", lambda x: (x == "positive").sum()),
               products=("parent_asin", "nunique"))
          .reset_index().rename(columns={"analysis_category": "category"}))
    for k in range(1, 6):
        ov[f"stars_{k}"] = d.groupby(["analysis_category", "brand"])["rating"].apply(lambda x: (x == k).sum()).to_numpy()
    ov["pct_negative"] = (ov["negative_reviews"] / ov["reviews"] * 100).round(2)
    ov["avg_rating"] = ov["avg_rating"].round(3)
    ov.to_csv(OUT_TABLEAU / "brand_overview.csv", index=False)

    rows, trend = [], []
    for t in THEMES:
        base = {"pain": "negative", "praise": "positive", "context": "negative"}[t["polarity"]]
        for cat in CATS:
            if compile_theme(t, cat) is None:
                continue
            sub = d[(d.analysis_category == cat) & (d.star_sentiment == base)]
            g = sub.groupby("brand")[t["id"]].agg(["size", "sum"]).reset_index()
            for b in g.itertuples():
                rows.append({"category": cat, "brand": b.brand, "theme_id": t["id"], "short_name": SHORT[t["id"]],
                             "polarity": t["polarity"], "group": t["level1"], "journey_stage": t["journey"],
                             "base": base, "base_reviews": b.size, "mentions": int(b.sum)})
            g = sub.groupby(["brand", "year"])[t["id"]].agg(["size", "sum"]).reset_index()
            for b in g.itertuples():
                trend.append({"category": cat, "brand": b.brand, "year": int(b.year), "theme_id": t["id"],
                              "short_name": SHORT[t["id"]], "polarity": t["polarity"], "base": base,
                              "base_reviews": b.size, "mentions": int(b.sum)})
    tb = pd.DataFrame(rows)
    tb["pct_of_base"] = (tb["mentions"] / tb["base_reviews"] * 100).round(2)
    tb.to_csv(OUT_TABLEAU / "theme_by_brand.csv", index=False)
    pd.DataFrame(trend).to_csv(OUT_TABLEAU / "theme_trend.csv", index=False)

    kd = pd.read_csv(OUT_TAB / "key_drivers.csv").rename(columns={"analysis_category": "category"})
    kd.insert(2, "short_name", kd["theme_id"].map(SHORT))
    kd.to_csv(OUT_TABLEAU / "key_drivers.csv", index=False)

    for f in sorted(OUT_TABLEAU.glob("*.csv")):
        print(f"{f.name:22s} {sum(1 for _ in open(f)) - 1:>8,} rows  {f.stat().st_size / 1e6:6.1f} MB")


if __name__ == "__main__":
    main()
