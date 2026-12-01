"""QA: recompute every number quoted in the README and the one-page findings from the
output tables, so the write-up can be checked against the data in one go.

    python src/qa_headline_numbers.py
"""
import pandas as pd

from config import OUT_TAB, DATA_PROCESSED

prev = pd.read_csv(OUT_TAB / "theme_prevalence.csv")
kd = pd.read_csv(OUT_TAB / "key_drivers.csv")
brand = pd.read_csv(OUT_TAB / "pain_by_brand.csv")
trend = pd.read_csv(OUT_TAB / "pain_trend_by_year.csv")
journey = pd.read_csv(OUT_TAB / "journey_stages.csv")
ser = pd.read_csv(OUT_TAB / "trend_seresto_safety.csv", index_col=0)


def p(cat, th):
    return prev[(prev.analysis_category == cat) & (prev.theme_id == th)]["pct_of_base"].iat[0]


def ame(cat, th):
    return kd[(kd.analysis_category == cat) & (kd.theme_id == th)]["ame_pp"].iat[0]


def b(cat, br, th, col="pct_of_negative"):
    return brand[(brand.analysis_category == cat) & (brand.brand == br) & (brand.theme_id == th)][col].iat[0]


def t(cat, th, yr):
    r = trend[(trend.analysis_category == cat) & (trend.theme_id == th) & (trend.year == yr)].iloc[0]
    return r["mentions"] / r["negative_reviews"] * 100          # exact, avoids double rounding


n = len(pd.read_parquet(DATA_PROCESSED / "reviews_clean.parquet", columns=["review_id"]))
checks = [
    ("Reviews in final dataset", "224,941", f"{n:,}"),
    ("Flea: 'doesn't work' share of negatives", "63%", f"{p('Flea & Tick', 'ineffective'):.1f}%"),
    ("Flea: 'doesn't work' effect", "+46 pts", f"{ame('Flea & Tick', 'ineffective'):.1f}"),
    ("Frontline / Advantage 'used to work' vs category", "~2x", f"{b('Flea & Tick', 'Frontline', 'changed_inconsistent', 'index_vs_category'):.0f} / {b('Flea & Tick', 'Advantage', 'changed_inconsistent', 'index_vs_category'):.0f} (index, 100 = category)"),
    ("Seresto counterfeit doubt", "11%, 3x", f"{b('Flea & Tick', 'Seresto', 'authenticity'):.1f}%, index {b('Flea & Tick', 'Seresto', 'authenticity', 'index_vs_category'):.0f}"),
    ("Seresto safety scare 2020 -> 2021", "2.5% -> 12.6%", f"{ser.loc[2020, 'Seresto']:.1f}% -> {ser.loc[2021, 'Seresto']:.1f}%"),
    ("Other flea brands safety scare", "~2.4%", f"{ser['Other 9 flea & tick brands'].min():.1f}-{ser['Other 9 flea & tick brands'].max():.1f}%"),
    ("Dog food: refusal / digestive / illness", "20% / 21% / 15%", f"{p('Dog Food', 'pet_rejects'):.1f} / {p('Dog Food', 'digestive_upset'):.1f} / {p('Dog Food', 'got_sick'):.1f}"),
    ("Dog food: spoiled effect", "+27 pts", f"{ame('Dog Food', 'contamination_defect'):.1f}"),
    ("Dog food: price complaints 2019 -> 2022", "3.8% -> 7.7%", f"{t('Dog Food', 'price_value', 2019):.1f} -> {t('Dog Food', 'price_value', 2022):.1f}"),
    ("Dog food: can't return 2019 -> 2023", "2.7% -> 6.6%", f"{t('Dog Food', 'returns_service', 2019):.1f} -> {t('Dog Food', 'returns_service', 2023):.1f}"),
    ("Litter: clumping / tracking / dust", "24% / 22% / 21%", f"{p('Cat Litter', 'clumping_fail'):.1f} / {p('Cat Litter', 'tracking_mess'):.1f} / {p('Cat Litter', 'dusty'):.1f}"),
    ("Litter: clumping effect", "+24 pts", f"{ame('Cat Litter', 'clumping_fail'):.1f}"),
    ("Nature's Miracle dust / okocat tracking", "48% / 38%", f"{b('Cat Litter', 'Nature' + chr(39) + 's Miracle', 'dusty'):.1f} / {b('Cat Litter', 'ökocat', 'tracking_mess'):.1f}"),
    ("PetSafe wears off (index)", "7x", f"{b('Cat Litter', 'PetSafe', 'wears_off', 'index_vs_category'):.0f}"),
    ("First-use share of negatives", "58-79%", f"{journey[journey.journey_stage == '3 First use'].pct_of_negative.min():.1f}-{journey[journey.journey_stage == '3 First use'].pct_of_negative.max():.1f}"),
    ("Before-purchase share of negatives", "3-8%", f"{journey[journey.journey_stage == '1 Before purchase'].pct_of_negative.min():.1f}-{journey[journey.journey_stage == '1 Before purchase'].pct_of_negative.max():.1f}"),
    ("Price effect on 1-2 star (all categories)", "<= 2 pts", ", ".join(f"{ame(c, 'price_value'):.1f}" for c in ['Dog Food', 'Cat Litter', 'Flea & Tick'])),
]
print(pd.DataFrame(checks, columns=["claim", "as written", "from the data"]).to_string(index=False))
