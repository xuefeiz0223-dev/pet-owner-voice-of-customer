"""Step 2a - Build a light product table from the metadata file.

Input : data/raw/meta_Pet_Supplies.jsonl(.gz)  (~493K products; every row is wide:
        image URLs, descriptions, feature bullets, ...)
Output: data/interim/meta_light.parquet         (one row per product, 9 columns)
        outputs/tables/category_paths.csv        (products and Amazon rating counts
                                                  under every category-path prefix)

Why stream instead of pd.read_json(...)?  We need 9 of the 14 fields, so we read
one line at a time, keep those fields and drop the rest. Memory use stays small
no matter how big the file is.

Run from the project root:  python src/01_build_meta_table.py
"""
import re
import time
from collections import Counter, defaultdict

import pandas as pd

from config import META_STEM, DATA_INTERIM, OUT_TAB
from utils_io import find_raw_file, open_lines, loads

PRICE_RE = re.compile(r"\d+(?:\.\d+)?")


def parse_price(value):
    """Price arrives as a float, a string such as '$12.99' or '12.99 - 15.99',
    or junk such as '—' / 'None'. Keep the first number, else missing."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = PRICE_RE.search(str(value).replace(",", ""))
    return float(match.group()) if match else None


def brand_from_details(details):
    """'details' is a dict of product attributes; it often holds 'Brand'."""
    if isinstance(details, str):           # occasionally stored as a JSON string
        try:
            details = loads(details)
        except Exception:
            return None
    if isinstance(details, dict):
        return details.get("Brand")
    return None


def main():
    path = find_raw_file(META_STEM)
    print(f"Reading {path.name}")
    t0 = time.time()
    rows = []
    n_products = Counter()
    n_ratings = defaultdict(int)

    with open_lines(path) as f:
        for i, line in enumerate(f, 1):
            item = loads(line)
            cats = item.get("categories") or []
            rating_number = item.get("rating_number") or 0
            rows.append({
                "parent_asin": item.get("parent_asin"),
                "product_title": item.get("title"),
                "store": item.get("store"),
                "brand_detail": brand_from_details(item.get("details")),
                "main_category": item.get("main_category"),
                "price": parse_price(item.get("price")),
                "average_rating": item.get("average_rating"),
                "rating_number": rating_number,
                "category_path": " > ".join(cats),
            })
            # Count every prefix of the path: 'Pet Supplies', 'Pet Supplies > Dogs', ...
            for depth in range(1, len(cats) + 1):
                prefix = " > ".join(cats[:depth])
                n_products[prefix] += 1
                n_ratings[prefix] += rating_number
            if i % 100_000 == 0:
                print(f"  {i:,} products read ({time.time() - t0:.0f}s)", flush=True)

    meta = pd.DataFrame(rows)
    meta.to_parquet(DATA_INTERIM / "meta_light.parquet", index=False)

    paths = pd.DataFrame({
        "category_path": list(n_products),
        "depth": [p.count(" > ") + 1 for p in n_products],
        "n_products": list(n_products.values()),
        "n_ratings_on_amazon": [n_ratings[p] for p in n_products],
    }).sort_values(["depth", "n_ratings_on_amazon"], ascending=[True, False])
    paths.to_csv(OUT_TAB / "category_paths.csv", index=False)

    print(f"\nDone in {time.time() - t0:.0f}s: {len(meta):,} products")
    print(f"Duplicate parent_asin rows: {meta['parent_asin'].duplicated().sum():,}")
    print(f"Products with an empty category path: {(meta['category_path'] == '').sum():,}")
    print(f"Products with a store (brand) value: {meta['store'].notna().mean():.1%}")
    print(f"Products with a price: {meta['price'].notna().mean():.1%}")


if __name__ == "__main__":
    main()
