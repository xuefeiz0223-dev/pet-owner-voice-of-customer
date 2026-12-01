"""Step 2c - Clean products and brands, remove duplicates, keep the top brands.

Input : data/interim/reviews_scope_from*.parquet (+ funnel json from step 02)
        data/interim/products_in_scope.parquet
Output: data/processed/reviews_clean.parquet    (final review-level dataset)
        data/processed/products_clean.parquet   (products of the selected brands)
        outputs/tables/data_funnel.csv           (rows kept/removed at every step)
        outputs/tables/brand_selection.csv       (all brands ranked; top N flagged)
"""
import json
import re

import numpy as np
import pandas as pd

from config import (DATA_INTERIM, DATA_PROCESSED, OUT_TAB, TOP_N_BRANDS, START_DATE,
                    BRAND_ALIASES, BRAND_DISPLAY, is_core_product)


def load_extracted_reviews():
    """Read every segment written by step 02 and check they cover the file exactly once."""
    funnels = [json.loads(p.read_text()) for p in sorted(OUT_TAB.glob("funnel_extract_from*.json"))]
    funnels.sort(key=lambda f: f["start_line"])
    expected = 0
    for f in funnels:
        if f["start_line"] != expected:
            raise RuntimeError(f"Segments are not contiguous at line {expected}. "
                               "Delete old reviews_scope_from*/funnel_extract_from* files and rerun step 02.")
        expected = f["end_line"]
    if not funnels or not funnels[-1]["completed"]:
        raise RuntimeError("Step 02 has not finished the whole file yet.")
    keys = ["lines_read", "in_3_categories", "since_start_date", "verified_purchase", "has_text"]
    totals = {k: sum(f[k] for f in funnels) for k in keys}
    parts = [pd.read_parquet(DATA_INTERIM / f"reviews_scope_from{f['start_line']:09d}.parquet")
             for f in funnels]
    return pd.concat(parts, ignore_index=True), totals


def brand_key(name):
    return re.sub(r"[^a-z0-9]", "", (name or "").lower().replace("ö", "o"))


def clean_brands(products, review_counts):
    """Store name -> analysis brand: fix mislabels, merge spellings, apply aliases."""
    p = products.copy()
    # 1) The 'store' field is occasionally wrong (e.g. a Seresto collar listed under
    #    the store 'Synovi'). If the product's own Brand attribute is what the title
    #    starts with, trust it over the store.
    title = p["product_title"].fillna("").str.lower()
    bd = p["brand_detail"].fillna("")
    starts_with_detail = np.array([t.startswith(b.lower()) for t, b in zip(title, bd)])
    starts_with_store = np.array([t.startswith(s.lower()) for t, s in zip(title, p["store"].fillna("~"))])
    use_detail = (bd != "").to_numpy() & starts_with_detail & ~starts_with_store
    p["brand_raw"] = np.where(use_detail, bd, p["store"].fillna("Unknown"))
    fixed = p[use_detail].assign(reviews=lambda d: d["parent_asin"].map(review_counts).fillna(0))
    print(f"Brand taken from product details instead of store: {use_detail.sum()} products, "
          f"{int(fixed['reviews'].sum()):,} reviews")
    print(fixed.sort_values("reviews", ascending=False)
          .head(5)[["store", "brand_raw", "reviews"]].to_string(index=False))
    # 2) Merge spelling variants: most-reviewed spelling wins unless BRAND_DISPLAY says otherwise.
    p["key"] = p["brand_raw"].map(brand_key)
    p["reviews"] = p["parent_asin"].map(review_counts).fillna(0)
    best = (p.groupby(["key", "brand_raw"])["reviews"].sum().reset_index()
            .sort_values("reviews", ascending=False).drop_duplicates("key")
            .set_index("key")["brand_raw"])
    p["brand"] = p["key"].map(BRAND_DISPLAY).fillna(p["key"].map(best))
    # 3) Sub-labels that are the same brand line (e.g. 'Purina Tidy Cats' = 'Tidy Cats').
    p["brand"] = p["key"].map(BRAND_ALIASES).fillna(p["brand"])
    return p.drop(columns=["key", "reviews"])


def main():
    reviews, totals = load_extracted_reviews()
    funnel = [
        ("All Pet Supplies reviews in the raw file", totals["lines_read"]),
        ("Product belongs to Dog Food / Cat Litter / Flea & Tick", totals["in_3_categories"]),
        (f"Written on or after {START_DATE}", totals["since_start_date"]),
        ("Verified purchase", totals["verified_purchase"]),
        ("Review text not empty", totals["has_text"]),
    ]
    assert len(reviews) == totals["has_text"]

    products = pd.read_parquet(DATA_INTERIM / "products_in_scope.parquet")
    products["is_core"] = [is_core_product(c, t, pth) for c, t, pth in
                           zip(products["analysis_category"], products["product_title"],
                               products["category_path"])]
    core_ids = set(products.loc[products["is_core"], "parent_asin"])
    non_core = products[~products["is_core"]]
    reviews = reviews[reviews["parent_asin"].isin(core_ids)]
    funnel.append(("Core products only (drop litter boxes/pads, flea combs, tick tools)", len(reviews)))

    # Duplicates: the same person posting the same text twice for one product, then the
    # same person pasting one text onto several products (e.g. every flavour they bought).
    # Keep the earliest copy. A stable sort with tie-breakers makes the result identical
    # on every run (an unstable sort could keep a different copy when timestamps tie).
    reviews = reviews.sort_values(["timestamp_ms", "parent_asin", "asin", "user_id"],
                                  kind="mergesort").reset_index(drop=True)
    reviews = reviews.drop_duplicates(["user_id", "parent_asin", "text_hash"])
    funnel.append(("Drop duplicates (same user + product + text)", len(reviews)))
    reviews = reviews.drop_duplicates(["user_id", "text_hash"])
    funnel.append(("Drop copy-pasted reviews (same user + text on another product)", len(reviews)))

    review_counts = reviews["parent_asin"].value_counts()
    products = clean_brands(products[products["is_core"]], review_counts)
    reviews = reviews.merge(products[["parent_asin", "analysis_category", "species", "brand"]],
                            on="parent_asin", how="left")

    # Rank brands inside each category by number of (clean) reviews; keep the top N.
    ranking = (reviews.groupby(["analysis_category", "brand"])
               .agg(reviews=("rating", "size"), avg_rating=("rating", "mean"),
                    products=("parent_asin", "nunique"))
               .reset_index().sort_values(["analysis_category", "reviews"], ascending=[True, False]))
    ranking["rank"] = ranking.groupby("analysis_category").cumcount() + 1
    ranking["share_of_category"] = ranking["reviews"] / ranking.groupby("analysis_category")["reviews"].transform("sum")
    ranking["selected"] = ranking["rank"] <= TOP_N_BRANDS
    ranking.round(4).to_csv(OUT_TAB / "brand_selection.csv", index=False)

    keep = ranking.loc[ranking["selected"], ["analysis_category", "brand"]]
    reviews = reviews.merge(keep, on=["analysis_category", "brand"], how="inner")
    funnel.append((f"Top {TOP_N_BRANDS} brands per category", len(reviews)))

    # Convenience columns used by every later step.
    ts = pd.to_datetime(reviews["timestamp_ms"], unit="ms", utc=True)
    reviews["review_date"] = ts.dt.tz_localize(None).dt.normalize()
    reviews["year"] = ts.dt.year.astype("int16")
    reviews["year_month"] = ts.dt.strftime("%Y-%m")
    reviews["star_sentiment"] = pd.cut(reviews["rating"], [0, 2, 3, 5],
                                       labels=["negative", "neutral", "positive"]).astype(str)
    reviews["n_words"] = reviews["text"].str.split().str.len().astype("int32")
    reviews = reviews.merge(products[["parent_asin", "product_title", "price", "category_path"]],
                            on="parent_asin", how="left")
    reviews.insert(0, "review_id", np.arange(1, len(reviews) + 1))
    reviews.to_parquet(DATA_PROCESSED / "reviews_clean.parquet", index=False)
    products.merge(keep, on=["analysis_category", "brand"]).to_parquet(
        DATA_PROCESSED / "products_clean.parquet", index=False)

    f = pd.DataFrame(funnel, columns=["step", "rows_remaining"])
    f["rows_removed"] = (-f["rows_remaining"].diff()).fillna(0).astype(int)
    f["pct_of_previous"] = (f["rows_remaining"] / f["rows_remaining"].shift()).round(4)
    f.to_csv(OUT_TAB / "data_funnel.csv", index=False)

    print(f"\nNon-core products removed: {len(non_core):,}")
    print("\n" + f.to_string(index=False))
    print("\nSelected brands:")
    print(ranking[ranking["selected"]][["analysis_category", "rank", "brand", "reviews",
                                        "avg_rating", "share_of_category"]]
          .round(3).to_string(index=False))
    print("\nFinal reviews per category:")
    print(reviews.groupby("analysis_category").agg(reviews=("rating", "size"),
                                                   avg_rating=("rating", "mean")).round(3).to_string())


if __name__ == "__main__":
    main()
