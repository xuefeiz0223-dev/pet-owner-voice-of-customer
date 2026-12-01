"""Step 6 - Rank pain points, look at trends, and run the key driver analysis.

Input : data/processed/reviews_clean.parquet, data/processed/review_themes.parquet
Output (outputs/tables/):
  pain_by_brand.csv           share of each brand's negative reviews mentioning each pain point
  pain_trend_by_year.csv      share of negative reviews mentioning each pain point, by year
  key_drivers.csv             logistic regression per category: odds ratios, 95% CI,
                              average marginal effect on P(1-2 star review), prevalence
  model_fit.csv               pseudo R2 and AUC per category model
  journey_stages.csv          share of negative reviews with a pain point at each journey stage

Key driver analysis: for each category, logit( P(rating <= 2) ) = themes + log(words).
Review length is a control: long reviews mention more themes AND tend to be negative.
The average marginal effect (AME) reads as: "mentioning this theme is associated with an
X percentage-point higher chance that the review is 1-2 stars, holding other themes fixed".
These are associations within the review text, not causal effects.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.metrics import roc_auc_score

from config import DATA_PROCESSED, OUT_TAB
from themes import THEMES, compile_theme

CATS = ["Dog Food", "Cat Litter", "Flea & Tick"]
BOOK = {t["id"]: t for t in THEMES}


def themes_for(cat, polarity=None):
    return [t["id"] for t in THEMES if compile_theme(t, cat) is not None
            and (polarity is None or t["polarity"] == polarity)]


def load():
    r = pd.read_parquet(DATA_PROCESSED / "reviews_clean.parquet",
                        columns=["review_id", "analysis_category", "brand", "rating",
                                 "star_sentiment", "year", "n_words"])
    tags = pd.read_parquet(DATA_PROCESSED / "review_themes.parquet")
    return r.merge(tags, on="review_id")


def pain_by_brand(d):
    rows = []
    for cat in CATS:
        neg = d[(d.analysis_category == cat) & (d.star_sentiment == "negative")]
        cat_avg = neg[themes_for(cat, "pain")].mean()
        for brand, g in neg.groupby("brand"):
            for th in themes_for(cat, "pain"):
                share = g[th].mean()
                rows.append({"analysis_category": cat, "brand": brand, "theme_id": th,
                             "theme": BOOK[th]["label"], "negative_reviews": len(g),
                             "mentions": int(g[th].sum()), "pct_of_negative": round(share * 100, 2),
                             "category_pct": round(cat_avg[th] * 100, 2),
                             "index_vs_category": round(share / cat_avg[th] * 100, 0) if cat_avg[th] > 0 else np.nan})
    out = pd.DataFrame(rows)
    out.to_csv(OUT_TAB / "pain_by_brand.csv", index=False)
    return out


def trend_by_year(d):
    rows = []
    for cat in CATS:
        c = d[d.analysis_category == cat]
        for yr, g in c.groupby("year"):
            neg = g[g.star_sentiment == "negative"]
            base = {"analysis_category": cat, "year": int(yr), "reviews": len(g),
                    "negative_reviews": len(neg), "pct_negative": round(len(neg) / len(g) * 100, 2)}
            for th in themes_for(cat, "pain"):
                rows.append({**base, "theme_id": th, "theme": BOOK[th]["label"],
                             "pct_of_negative": round(neg[th].mean() * 100, 2), "mentions": int(neg[th].sum())})
    out = pd.DataFrame(rows)
    out.to_csv(OUT_TAB / "pain_trend_by_year.csv", index=False)
    return out


def key_drivers(d):
    rows, fits = [], []
    for cat in CATS:
        c = d[d.analysis_category == cat].copy()
        ths = [t for t in themes_for(cat) if c[t].sum() >= 100]      # need enough mentions to estimate
        X = c[ths].astype(float)
        X["log_words"] = np.log1p(c["n_words"])
        X = sm.add_constant(X)
        y = (c["rating"] <= 2).astype(int)
        res = sm.Logit(y, X).fit(disp=False, maxiter=200)
        ame = res.get_margeff(at="overall", method="dydx", dummy=True).summary_frame()
        ci = res.conf_int()
        p_hat = res.predict(X)
        fits.append({"analysis_category": cat, "reviews": len(c), "pct_negative": round(y.mean() * 100, 2),
                     "themes_in_model": len(ths), "pseudo_r2": round(res.prsquared, 3),
                     "auc": round(roc_auc_score(y, p_hat), 3)})
        for th in ths:
            rows.append({"analysis_category": cat, "theme_id": th, "theme": BOOK[th]["label"],
                         "polarity": BOOK[th]["polarity"], "group": BOOK[th]["level1"],
                         "journey_stage": BOOK[th]["journey"],
                         "prevalence_all_pct": round(c[th].mean() * 100, 2),
                         "prevalence_negative_pct": round(c.loc[y == 1, th].mean() * 100, 2),
                         "odds_ratio": round(np.exp(res.params[th]), 3),
                         "or_ci_low": round(np.exp(ci.loc[th, 0]), 3), "or_ci_high": round(np.exp(ci.loc[th, 1]), 3),
                         "p_value": res.pvalues[th],
                         "ame_pp": round(ame.loc[th, "dy/dx"] * 100, 2),
                         "ame_ci_low_pp": round(ame.loc[th, "Conf. Int. Low"] * 100, 2),
                         "ame_ci_high_pp": round(ame.loc[th, "Cont. Int. Hi."] * 100, 2)})
    kd = pd.DataFrame(rows)
    # 'impact x reach': how much of the category's negativity is associated with each theme
    kd["importance"] = (kd["ame_pp"].clip(lower=0) * kd["prevalence_all_pct"] / 100).round(3)
    kd.to_csv(OUT_TAB / "key_drivers.csv", index=False)
    pd.DataFrame(fits).to_csv(OUT_TAB / "model_fit.csv", index=False)
    return kd, pd.DataFrame(fits)


def journey(d):
    stages = sorted({t["journey"] for t in THEMES})
    rows = []
    for cat in CATS:
        neg = d[(d.analysis_category == cat) & (d.star_sentiment == "negative")]
        for st in stages:
            ths = [t for t in themes_for(cat, "pain") if BOOK[t]["journey"] == st]
            if not ths:
                continue
            rows.append({"analysis_category": cat, "journey_stage": st, "pain_themes": ", ".join(ths),
                         "pct_of_negative": round(neg[ths].any(axis=1).mean() * 100, 2)})
    out = pd.DataFrame(rows)
    out.to_csv(OUT_TAB / "journey_stages.csv", index=False)
    return out


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    d = load()
    pb = pain_by_brand(d)
    tr = trend_by_year(d)
    kd, fits = key_drivers(d)
    js = journey(d)
    print("== model fit ==\n", fits.to_string(index=False))
    for cat in CATS:
        k = kd[kd.analysis_category == cat].sort_values("ame_pp", ascending=False)
        print(f"\n== {cat}: key drivers (AME, percentage points) ==")
        print(k[["theme_id", "polarity", "prevalence_all_pct", "prevalence_negative_pct", "odds_ratio",
                 "ame_pp", "ame_ci_low_pp", "ame_ci_high_pp", "importance"]].to_string(index=False))
    print("\n== journey ==\n", js.drop(columns="pain_themes").to_string(index=False))
