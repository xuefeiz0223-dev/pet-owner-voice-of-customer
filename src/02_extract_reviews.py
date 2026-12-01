"""Step 2b - Stream all 16.8M reviews and keep only the ones we need.

Filters, applied in this order (each step is counted for the README funnel):
  1. the product is in one of our 3 analysis categories (see config.CATEGORY_RULES)
  2. written on/after START_DATE
  3. verified purchase
  4. review text is not empty (after removing HTML line breaks)

Input : data/raw/Pet_Supplies.jsonl(.gz), data/interim/meta_light.parquet
Output: data/interim/products_in_scope.parquet   (products of the 3 categories)
        data/interim/reviews_scope_from<START>.parquet
        outputs/tables/funnel_extract_from<START>.json

Speed trick: JSON parsing is the slow part. Before parsing a line we pull the
parent_asin out with a plain byte search and skip the line if the product is
not one of ours, so only candidate lines get a full JSON parse.

Usage (on a laptop the whole file takes a few minutes in one go):
    python src/02_extract_reviews.py
If your machine kills long jobs, run it in segments; step 03 merges them:
    python src/02_extract_reviews.py --time-budget 150
    python src/02_extract_reviews.py --start <end_line printed above> --time-budget 150
"""
import argparse
import collections
import hashlib
import html
import itertools
import json
import re
import time

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from config import REVIEW_STEM, START_DATE, DATA_INTERIM, OUT_TAB, assign_category
from utils_io import find_raw_file, open_lines, loads

KEY = b'"parent_asin":'
HTML_TAG_RE = re.compile(r"</?(?:br|p|a|b|i|u|em|strong|span|div)\b[^>]*>", re.IGNORECASE)
SPACE_RE = re.compile(r"\s+")
FLUSH_EVERY = 100_000

SCHEMA = pa.schema([
    ("parent_asin", pa.string()),
    ("asin", pa.string()),
    ("user_id", pa.string()),
    ("rating", pa.int8()),
    ("title", pa.string()),
    ("text", pa.string()),
    ("timestamp_ms", pa.int64()),
    ("helpful_vote", pa.int32()),
    ("n_images", pa.int16()),
    ("text_hash", pa.int64()),
])


def parent_asin_of(line: bytes):
    """Pull the parent_asin value out of a raw JSON line without parsing it."""
    i = line.find(KEY)
    if i < 0:
        return None
    j = line.find(b'"', i + len(KEY))      # opening quote of the value
    k = line.find(b'"', j + 1)             # closing quote
    return line[j + 1:k]


def clean_text(s):
    """Amazon text contains HTML line breaks (<br />) and entities (&#34;)."""
    if not s:
        return ""
    s = HTML_TAG_RE.sub(" ", s)
    s = html.unescape(s)
    return SPACE_RE.sub(" ", s).strip()


def text_hash(s):
    """64-bit fingerprint of the text, so duplicates can be found without loading text."""
    digest = hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, "little", signed=True)


def build_product_scope():
    """Tag every product with its analysis category and keep the in-scope ones."""
    meta = pd.read_parquet(DATA_INTERIM / "meta_light.parquet")
    meta["analysis_category"] = meta["category_path"].map(assign_category)
    scope = meta[meta["analysis_category"].notna()].copy()
    scope["species"] = scope["category_path"].str.extract(r"^Pet Supplies > (Dogs|Cats)")[0]
    scope.to_parquet(DATA_INTERIM / "products_in_scope.parquet", index=False)
    print("Products per analysis category:")
    print(scope["analysis_category"].value_counts().to_string())
    return set(scope["parent_asin"].str.encode("utf-8"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=0,
                    help="skip this many lines first (for segmented runs)")
    ap.add_argument("--time-budget", type=float, default=None,
                    help="stop cleanly after this many seconds and print where to resume")
    args = ap.parse_args()
    t0 = time.time()

    target = build_product_scope()
    start_ms = int(pd.Timestamp(START_DATE, tz="UTC").timestamp() * 1000)
    tag = f"_from{args.start:09d}"
    out_path = DATA_INTERIM / f"reviews_scope{tag}.parquet"
    funnel_path = OUT_TAB / f"funnel_extract{tag}.json"

    counts = collections.OrderedDict(lines_read=0, in_3_categories=0, since_start_date=0,
                                     verified_purchase=0, has_text=0)
    batch = {name: [] for name in SCHEMA.names}
    writer = pq.ParquetWriter(out_path, SCHEMA, compression="zstd")

    def flush():
        if batch["parent_asin"]:
            writer.write_table(pa.Table.from_pydict(batch, schema=SCHEMA))
            for values in batch.values():
                values.clear()

    completed = True
    n = 0
    with open_lines(find_raw_file(REVIEW_STEM)) as f:
        if args.start:
            collections.deque(itertools.islice(f, args.start), maxlen=0)  # fast skip
        for line in f:
            if args.time_budget and n % 50_000 == 0 and time.time() - t0 > args.time_budget:
                completed = False
                break
            n += 1
            if n % 2_000_000 == 0:
                print(f"  {args.start + n:,} lines, kept {counts['has_text']:,} "
                      f"({time.time() - t0:.0f}s)", flush=True)
            if parent_asin_of(line) not in target:
                continue
            r = loads(line)
            counts["in_3_categories"] += 1
            if (r.get("timestamp") or 0) < start_ms:
                continue
            counts["since_start_date"] += 1
            if not r.get("verified_purchase"):
                continue
            counts["verified_purchase"] += 1
            text = clean_text(r.get("text"))
            if not text:
                continue
            counts["has_text"] += 1
            batch["parent_asin"].append(r["parent_asin"])
            batch["asin"].append(r.get("asin"))
            batch["user_id"].append(r.get("user_id"))
            batch["rating"].append(int(r.get("rating") or 0))
            batch["title"].append(clean_text(r.get("title")))
            batch["text"].append(text)
            batch["timestamp_ms"].append(int(r["timestamp"]))
            batch["helpful_vote"].append(int(r.get("helpful_vote") or 0))
            batch["n_images"].append(len(r.get("images") or []))
            batch["text_hash"].append(text_hash(text))
            if len(batch["parent_asin"]) >= FLUSH_EVERY:
                flush()
    flush()
    writer.close()

    counts["lines_read"] = n
    info = {"start_line": args.start, "end_line": args.start + n, "completed": completed,
            "seconds": round(time.time() - t0, 1), **counts}
    funnel_path.write_text(json.dumps(info, indent=2))
    print(json.dumps(info, indent=2))
    if not completed:
        print(f"\nStopped early. Resume with:  --start {args.start + n}")


if __name__ == "__main__":
    main()
