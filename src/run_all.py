"""Rebuild every output from the two raw files, in order.

    python src/run_all.py

Needs data/raw/Pet_Supplies.jsonl(.gz) and data/raw/meta_Pet_Supplies.jsonl(.gz).
Takes about 5-10 minutes on a laptop. The hand-validation steps (07 sample, 08 score)
are interactive and are not re-run here; their labelled results live in outputs/.
"""
import subprocess
import sys
import time
from pathlib import Path

SRC = Path(__file__).resolve().parent
STEPS = [
    "01_build_meta_table.py",   # product table + category tree
    "02_extract_reviews.py",    # stream 16.8M reviews, keep the 3 categories
    "03_clean_select.py",       # clean products/brands, dedupe, top 10 brands
    "04_eda.py",                # exploratory charts
    "05_sentiment.py",          # VADER vs stars
    "06_tagging.py",            # apply the codebook
    "09_gap_check_tfidf.py",    # what untagged negatives talk about
    "10_key_drivers.py",        # pain ranking, trends, logistic regression
    "11_charts_insights.py",    # insight charts
    "12_export_tableau.py",     # tables for Tableau
]

if __name__ == "__main__":
    for step in STEPS:
        t0 = time.time()
        print(f"\n=== {step} ===", flush=True)
        subprocess.run([sys.executable, str(SRC / step)], check=True)
        print(f"--- {step} done in {time.time() - t0:.0f}s", flush=True)
