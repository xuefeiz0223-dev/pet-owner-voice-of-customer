"""Step 5e (bonus) - What do the untagged negative reviews talk about?

Compares negative reviews that received NO pain-point tag against those that did,
using TF-IDF on 1-3 word phrases. Phrases much more typical of the untagged group
point at themes the codebook does not cover yet.

Output: outputs/tables/gap_check_untagged_phrases.csv
"""
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from config import DATA_PROCESSED, DATA_INTERIM, OUT_TAB
from themes import THEMES

PAIN = [t["id"] for t in THEMES if t["polarity"] == "pain"]


def main():
    text = pd.read_parquet(DATA_INTERIM / "text_normalized.parquet")
    meta = pd.read_parquet(DATA_PROCESSED / "reviews_clean.parquet", columns=["review_id", "star_sentiment"])
    tags = pd.read_parquet(DATA_PROCESSED / "review_themes.parquet")
    d = text.merge(meta, on="review_id").merge(tags, on="review_id")
    d = d[d["star_sentiment"] == "negative"].copy()
    d["untagged"] = ~d[PAIN].any(axis=1)
    rows = []
    for cat, g in d.groupby("analysis_category"):
        vec = TfidfVectorizer(ngram_range=(1, 3), min_df=20, max_df=0.4, stop_words="english",
                              sublinear_tf=True)
        X = vec.fit_transform(g["text_norm"])
        terms = np.array(vec.get_feature_names_out())
        un = np.asarray(X[g["untagged"].to_numpy()].mean(axis=0)).ravel()
        tg = np.asarray(X[~g["untagged"].to_numpy()].mean(axis=0)).ravel()
        score = un - tg                                  # more typical of untagged reviews
        top = np.argsort(score)[::-1][:25]
        for rank, i in enumerate(top, 1):
            rows.append({"analysis_category": cat, "rank": rank, "phrase": terms[i],
                         "tfidf_untagged": round(un[i], 4), "tfidf_tagged": round(tg[i], 4)})
        print(f"\n{cat}: {g['untagged'].mean():.1%} of {len(g):,} negative reviews have no pain tag")
        print(", ".join(terms[top]))
    pd.DataFrame(rows).to_csv(OUT_TAB / "gap_check_untagged_phrases.csv", index=False)


if __name__ == "__main__":
    main()
