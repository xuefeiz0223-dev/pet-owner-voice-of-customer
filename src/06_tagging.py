"""Step 5 - Apply the codebook (src/themes.py) to every review.

Input : data/processed/reviews_clean.parquet
Output: data/processed/review_themes.parquet   one row per review, one True/False column per theme
        outputs/tables/theme_prevalence.csv     how often each theme appears, by category
        outputs/tables/tag_coverage.csv         share of reviews that get at least one theme
        docs/codebook.csv                       the coding frame (definitions, groups, journey)

Runs the regex rules in parallel (one job per theme x category).
"""
import multiprocessing as mp
import time

import numpy as np
import pandas as pd

from config import DATA_PROCESSED, DATA_INTERIM, OUT_TAB, ROOT
from themes import THEMES, normalize, compile_theme, codebook_table

TEXT_CACHE = DATA_INTERIM / "text_normalized.parquet"
_TEXTS = {}


def _load_texts():
    global _TEXTS
    df = pd.read_parquet(TEXT_CACHE)
    _TEXTS = {cat: g["text_norm"].tolist() for cat, g in df.groupby("analysis_category")}


def _run_job(job):
    theme_idx, category = job
    compiled = compile_theme(THEMES[theme_idx], category)
    texts = _TEXTS[category]
    mask, inc, raw = compiled
    hits = np.zeros(len(texts), dtype=bool)
    for i, t in enumerate(texts):
        m = mask.sub(" ~ ", t) if mask is not None else t
        if (inc is not None and inc.search(m)) or (raw is not None and raw.search(t)):
            hits[i] = True
    return theme_idx, category, hits


def main():
    t0 = time.time()
    df = pd.read_parquet(DATA_PROCESSED / "reviews_clean.parquet",
                         columns=["review_id", "analysis_category", "rating", "star_sentiment",
                                  "title", "text"])
    df["text_norm"] = (df["title"].fillna("") + " . " + df["text"]).map(normalize)
    df = df.sort_values(["analysis_category", "review_id"]).reset_index(drop=True)
    df[["review_id", "analysis_category", "text_norm"]].to_parquet(TEXT_CACHE, index=False)

    jobs = [(i, c) for i, t in enumerate(THEMES) for c in df["analysis_category"].unique()
            if compile_theme(t, c) is not None]
    with mp.Pool(4, initializer=_load_texts) as pool:
        results = pool.map(_run_job, jobs, chunksize=1)

    tags = pd.DataFrame({"review_id": df["review_id"]})
    for t in THEMES:
        tags[t["id"]] = False
    for theme_idx, category, hits in results:
        rows = np.flatnonzero((df["analysis_category"] == category).to_numpy())
        tags.loc[rows, THEMES[theme_idx]["id"]] = hits
    tags.to_parquet(DATA_PROCESSED / "review_themes.parquet", index=False)

    # Prevalence: pain points measured among negative reviews, praise among positive ones.
    book = codebook_table()
    book.to_csv(ROOT / "docs" / "codebook.csv", index=False)
    d = df[["review_id", "analysis_category", "star_sentiment"]].merge(tags, on="review_id")
    rows = []
    for cat, g in d.groupby("analysis_category"):
        for t in THEMES:
            if compile_theme(t, cat) is None:
                continue
            base = {"pain": "negative", "praise": "positive"}.get(t["polarity"])
            sub = g if base is None else g[g["star_sentiment"] == base]
            rows.append({"analysis_category": cat, "theme_id": t["id"], "theme": t["label"],
                         "group": t["level1"], "polarity": t["polarity"], "base": base or "all",
                         "base_reviews": len(sub), "mentions": int(sub[t["id"]].sum()),
                         "pct_of_base": round(sub[t["id"]].mean() * 100, 2),
                         "pct_in_negative": round(g.loc[g.star_sentiment == "negative", t["id"]].mean() * 100, 2),
                         "pct_in_positive": round(g.loc[g.star_sentiment == "positive", t["id"]].mean() * 100, 2)})
    prev = pd.DataFrame(rows)
    prev.to_csv(OUT_TAB / "theme_prevalence.csv", index=False)

    pain = [t["id"] for t in THEMES if t["polarity"] == "pain"]
    praise = [t["id"] for t in THEMES if t["polarity"] == "praise"]
    d["any_pain"] = d[pain].any(axis=1)
    d["any_praise"] = d[praise].any(axis=1)
    cov = (d.groupby(["analysis_category", "star_sentiment"])[["any_pain", "any_praise"]]
           .mean().mul(100).round(1).reset_index())
    cov.to_csv(OUT_TAB / "tag_coverage.csv", index=False)

    print(f"Tagged {len(df):,} reviews with {len(THEMES)} themes in {time.time() - t0:.0f}s")
    print("\nCoverage (% of reviews with at least one pain / praise theme):")
    print(cov.to_string(index=False))
    for cat in ["Dog Food", "Cat Litter", "Flea & Tick"]:
        p = prev[prev.analysis_category == cat]
        print(f"\n== {cat}: pain points (% of negative reviews) ==")
        print(p[p.polarity == "pain"].sort_values("pct_of_base", ascending=False)
              [["theme_id", "pct_of_base", "pct_in_positive", "mentions"]].to_string(index=False))
        print(f"-- praise points (% of positive reviews) --")
        print(p[p.polarity != "pain"].sort_values("pct_of_base", ascending=False)
              [["theme_id", "pct_of_base", "pct_in_negative", "mentions"]].to_string(index=False))


if __name__ == "__main__":
    main()
