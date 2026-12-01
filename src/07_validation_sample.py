"""Step 5c - Draw a validation sample of tags to check by hand.

For each theme we sample tagged reviews (stratified, so rare themes are checked
too), show the phrase that triggered the tag, and leave a 'correct' column to fill
in (Y / N). 08_score_validation.py then computes precision.

Usage: python src/07_validation_sample.py --round 1 --n 100 --seed 1
"""
import argparse
import re

import pandas as pd

from config import DATA_PROCESSED, DATA_INTERIM, OUT_SAMPLES
from themes import THEMES, compile_theme


def snippet(text, theme, category, width=90):
    mask, inc, raw = compile_theme(theme, category)
    masked = mask.sub(" ~ ", text) if mask is not None else text
    m = inc.search(masked) if inc is not None else None
    src = masked
    if m is None and raw is not None:
        m, src = raw.search(text), text
    if m is None:
        return ""
    a, b = max(0, m.start() - width), min(len(src), m.end() + width)
    return src[a:m.start()] + "[[" + src[m.start():m.end()] + "]]" + src[m.end():b]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--themes", default="", help="comma-separated theme ids for a targeted round")
    ap.add_argument("--per-theme", type=int, default=10)
    args = ap.parse_args()

    tags = pd.read_parquet(DATA_PROCESSED / "review_themes.parquet")
    text = pd.read_parquet(DATA_INTERIM / "text_normalized.parquet")
    meta = pd.read_parquet(DATA_PROCESSED / "reviews_clean.parquet",
                           columns=["review_id", "rating", "brand"])
    d = text.merge(meta, on="review_id").merge(tags, on="review_id")

    # Allocation: 3 tags per theme, plus extra for the most frequent pain themes.
    freq = tags[[t["id"] for t in THEMES]].sum().sort_values(ascending=False)
    alloc = {t["id"]: 3 for t in THEMES}
    extra = args.n - sum(alloc.values())
    pain_by_freq = [k for k in freq.index if next(t for t in THEMES if t["id"] == k)["polarity"] == "pain"]
    for k in pain_by_freq[:max(extra, 0)]:
        alloc[k] += 1

    if args.themes:                       # targeted round: fixed number per listed theme
        alloc = {k: args.per_theme for k in args.themes.split(",")}
    rows = []
    for t in [t for t in THEMES if t["id"] in alloc]:
        pool = d[d[t["id"]]]
        take = pool.sample(min(alloc[t["id"]], len(pool)), random_state=args.seed + len(t["id"]))
        for r in take.itertuples():
            rows.append({"theme_id": t["id"], "theme": t["label"], "polarity": t["polarity"],
                         "review_id": r.review_id, "category": r.analysis_category, "brand": r.brand,
                         "rating": r.rating, "trigger": snippet(r.text_norm, t, r.analysis_category),
                         "text": r.text_norm[:700], "correct": "", "note": ""})
    out = pd.DataFrame(rows).sample(frac=1, random_state=args.seed).reset_index(drop=True)
    out.insert(0, "sample_id", range(1, len(out) + 1))
    path = OUT_SAMPLES / f"validation_round{args.round}.csv"
    out.to_csv(path, index=False)
    print(f"wrote {path.name}: {len(out)} tags across {out.theme_id.nunique()} themes")


if __name__ == "__main__":
    main()
