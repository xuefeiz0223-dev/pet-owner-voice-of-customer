"""Step 5d - Score a hand-labelled validation round (precision of the tags).

Two numbers are reported:
  * sample precision   share of the sampled tags judged correct. Every theme
                       gets ~3 checks, so rare themes count as much as common ones.
  * weighted precision each theme's precision weighted by how often it is tagged
                       in the full data = estimated precision of a random tag.

Usage: python src/08_score_validation.py --round 1
"""
import argparse

import pandas as pd

from config import DATA_PROCESSED, OUT_SAMPLES, OUT_TAB
from themes import THEMES


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, default=1)
    args = ap.parse_args()
    v = pd.read_csv(OUT_SAMPLES / f"validation_round{args.round}.csv")
    v = v[v["correct"].isin(["Y", "N"])]
    v["ok"] = v["correct"] == "Y"
    tags = pd.read_parquet(DATA_PROCESSED / "review_themes.parquet")
    freq = tags[[t["id"] for t in THEMES]].sum()

    by_theme = v.groupby("theme_id").agg(checked=("ok", "size"), correct=("ok", "sum"))
    by_theme["precision"] = by_theme["correct"] / by_theme["checked"]
    by_theme["tags_in_data"] = freq.reindex(by_theme.index)
    weighted = (by_theme["precision"] * by_theme["tags_in_data"]).sum() / by_theme["tags_in_data"].sum()
    by_pol = v.groupby("polarity")["ok"].agg(["size", "mean"])

    summary = pd.DataFrame([
        {"round": args.round, "measure": "sample precision (themes equally weighted)",
         "value": round(v["ok"].mean() * 100, 1), "n": len(v)},
        {"round": args.round, "measure": "precision weighted by theme frequency",
         "value": round(weighted * 100, 1), "n": len(v)},
    ] + [{"round": args.round, "measure": f"sample precision - {p}", "value": round(r["mean"] * 100, 1),
          "n": int(r["size"])} for p, r in by_pol.iterrows()])
    path = OUT_TAB / "validation_summary.csv"
    old = pd.read_csv(path) if path.exists() else pd.DataFrame()
    if not old.empty:
        old = old[old["round"] != args.round]
    pd.concat([old, summary]).to_csv(path, index=False)
    by_theme.round(3).to_csv(OUT_TAB / f"validation_round{args.round}_by_theme.csv")
    print(summary.to_string(index=False))
    print("\nThemes with errors:")
    print(by_theme[by_theme["precision"] < 1].round(2).to_string())


if __name__ == "__main__":
    main()
