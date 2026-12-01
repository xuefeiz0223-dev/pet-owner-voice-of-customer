"""Shared paths and analysis parameters for the pet-owner voice-of-customer project.

Every script imports from here, so changing a parameter (e.g. the start date or
the number of brands) in this one file changes the whole pipeline.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA_RAW = ROOT / "data" / "raw"
DATA_INTERIM = ROOT / "data" / "interim"
DATA_PROCESSED = ROOT / "data" / "processed"
OUT_FIG = ROOT / "outputs" / "figures"
OUT_TAB = ROOT / "outputs" / "tables"
OUT_TABLEAU = ROOT / "outputs" / "tableau"
OUT_SAMPLES = ROOT / "outputs" / "samples"

REVIEW_STEM = "Pet_Supplies"        # data/raw/Pet_Supplies.jsonl.gz
META_STEM = "meta_Pet_Supplies"     # data/raw/meta_Pet_Supplies.jsonl.gz

# ---- Scope ------------------------------------------------------------------
START_DATE = "2019-01-01"   # keep reviews written on/after this date (UTC)
TOP_N_BRANDS = 10           # brands kept per category, ranked by review count

# An analysis category is defined by one or more prefixes of the Amazon
# category path in the product metadata ('categories' list, joined with " > ").
# A product belongs to a category if its path starts with ANY listed prefix.
CATEGORY_RULES = {
    "Dog Food": ["Pet Supplies > Dogs > Food"],
    "Cat Litter": ["Pet Supplies > Cats > Litter & Housebreaking > Litter"],
    "Flea & Tick": ["Pet Supplies > Dogs > Flea & Tick Control",
                    "Pet Supplies > Cats > Flea & Tick Control"],
}


def assign_category(category_path):
    """Return the analysis category for an Amazon category path, or None."""
    if not category_path:
        return None
    for label, prefixes in CATEGORY_RULES.items():
        for prefix in prefixes:
            if category_path == prefix or category_path.startswith(prefix + " > "):
                return label
    return None


for _d in (DATA_INTERIM, DATA_PROCESSED, OUT_FIG, OUT_TAB, OUT_TABLEAU, OUT_SAMPLES):
    _d.mkdir(parents=True, exist_ok=True)


# ---- Product cleaning (applied in step 03) ------------------------------------
# Amazon's category tree is noisy: the "Litter" node also holds automatic litter
# boxes, pads and deodorizers, and "Flea & Tick Control" holds combs and tick
# tools. Their complaints (motors jamming, comb teeth) would pollute the analysis
# of the core products, so they are removed and counted in the data funnel.
WEIGHT_RE = r"\d+(?:\.\d+)?\s*-?\s*(?:lb|lbs|pound|pounds|kg)\b"
LITTER_HARDWARE_RE = r"self[- ]?cleaning|automatic|purifier|\bpads?\b|\bliners?\b|deodori[sz]er|\bmats?\b"
LITTER_BOX_RE = r"litter (?:box(?:es)?|system)"     # hardware, unless a weight is stated
FLEA_TOOL_PATH_RE = r"Tick Remover Tools|Flea Combs"


def is_core_product(category, title, path):
    """True if the product is the kind of product the category is meant to study."""
    import re
    title = title or ""
    if category == "Cat Litter":
        if re.search(LITTER_HARDWARE_RE, title, re.I):
            return False
        if re.search(LITTER_BOX_RE, title, re.I) and not re.search(WEIGHT_RE, title, re.I):
            return False
    if category == "Flea & Tick" and re.search(FLEA_TOOL_PATH_RE, path or ""):
        return False
    return True


# ---- Brand clean-up (applied in step 03) -------------------------------------
# Brands are matched on a key = lower-case letters/digits only, so "FRONTLINE" and
# "Frontline", or "Dr. Elsey's" and "Dr.Elsey's", become one brand.
BRAND_ALIASES = {            # key -> brand name used in the analysis
    "purinatidycats": "Tidy Cats",
    "tidycats": "Tidy Cats",
    "purinayesterdaysnews": "Yesterday's News",
}
BRAND_DISPLAY = {            # key -> nicer spelling for charts
    "frontline": "Frontline", "hartz": "Hartz", "k9advantix": "K9 Advantix",
    "drelseys": "Dr. Elsey's", "stellachewys": "Stella & Chewy's",
    "tasteofthewild": "Taste of the Wild", "victor": "Victor",
    "diamondnaturals": "Diamond Naturals", "sentrypetcare": "Sentry",
    "wag": "Wag", "okocat": "ökocat", "worldsbestcatlitter": "World's Best",
}
