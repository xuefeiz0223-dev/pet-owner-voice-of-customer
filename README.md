# Pet Owner Voice of Customer

**What turns a pet-product review into a 1–2★ review, and what brands can do about it.**
A text-analytics and key-driver study of **224,941 verified Amazon reviews** (Jan 2019 – Sep 2023)
for the top 10 brands in three categories: **dog food, cat litter, and flea & tick**.

> **Headline:** pet owners forgive a high price, not a product that fails at first use.
> 58–79% of negative reviews describe a first-use problem; price complaints barely move ratings (≤2 points).

- 📄 One-page findings: [`docs/Findings_OnePager.pdf`](docs/Findings_OnePager.pdf)
- 📊 Interactive dashboard (Tableau Public): [Pet Owner Voice of Customer](https://public.tableau.com/app/profile/xuefei.zhong/viz/PetOwnerVoiceofCustomer/PetOwnerVoiceofCustomer) — pick a category and a brand to see review volume, the problems behind 1–2★ reviews, how they moved over time, and each brand's weak spots versus its category

---

## Key findings

| | Finding | Recommendation for brands |
|---|---|---|
| 1 | **Flea & tick: efficacy and trust decide the rating.** "Doesn't work" appears in 63% of negative reviews and adds **46 points** to the chance of a 1–2★ review, the largest driver in the study. "It used to work" complaints run ~2× the category rate for Frontline and Advantage; 11% of Seresto's negative reviews doubt the collar is genuine (3×). | Make efficacy checkable and trust visible: a "not working?" guide (dosing, home treatment, resistance), serial-number authenticity checks, and a ready safety-communication plan. |
| 2 | **Dog food: the pet's reaction makes or breaks the review.** Refusal (20%), digestive upset (21%) and illness (15%) lead negative reviews; spoiled or contaminated food hurts most per mention (+27 points). Price complaints doubled (3.8% → 7.7% of negatives, 2019–22) and "can't return it" rose from 2.7% to 6.6%. | A "picky pet" guarantee that refunds without a return, a gradual-switch feeding guide with first orders, and lot-freshness audits for online inventory. |
| 3 | **Cat litter: the basics fail, and bold claims make it worse.** Poor clumping (24% of negatives, +24 points), tracking (22%) and dust (21%) dominate; 29% of dust complaints quote a "dust-free"/"low-dust" claim back at the brand. Each brand has a signature weak spot (dust: Nature's Miracle 48% of its negatives; tracking: ökocat 38%). | Fix the brand's signature weak spot first; back each performance claim with a published test, or soften it. |

<p align="center"><img src="outputs/figures/fig08_key_driver_matrix.png" width="100%"></p>

**Shifts over time:** Seresto's negative reviews citing a safety scare rose from 2.5% (2020) to 12.6% (2021),
in step with the March 2021 news reports on EPA incident data, while the other nine flea & tick brands stayed near 2.4%.
(Incident reports do not establish causation; the point is how a news event shows up in customer voice.)

<p align="center"><img src="outputs/figures/fig09_trend_stories.png" width="100%"></p>
<p align="center"><img src="outputs/figures/fig07_top_pain_points.png" width="70%"></p>
<p align="center"><img src="outputs/figures/fig10_brand_heatmap.png" width="70%"></p>

---

## Data

**Source:** Amazon Reviews 2023, McAuley Lab, UC San Diego (Hou et al., 2024, [arXiv:2403.03952](https://arxiv.org/abs/2403.03952)),
Pet Supplies files: `Pet_Supplies.jsonl` (16.8M reviews) and `meta_Pet_Supplies.jsonl` (492,798 products).
Used for education and portfolio purposes only. The raw files are not included in this repository
(see *Reproduce* below).

**Scope:** three categories defined by Amazon's category tree
(`Dogs > Food`, `Cats > Litter & Housebreaking > Litter`, `Dogs/Cats > Flea & Tick Control`),
reviews written 2019-01-01 or later, verified purchases, top 10 brands per category by review count.

| Step | Rows remaining | Removed |
|---|---:|---:|
| All Pet Supplies reviews | 16,827,862 | |
| Product in one of the 3 categories | 834,656 | 15,993,206 |
| Written on/after 2019-01-01 | 467,952 | 366,704 |
| Verified purchase | 423,718 | 44,234 |
| Review text not empty | 422,845 | 873 |
| Core products only (drop litter boxes/pads, flea combs, tick tools) | 395,917 | 26,928 |
| Drop duplicates (same user + product + text) | 392,412 | 3,505 |
| Drop copy-pasted reviews (same user + text on another product) | 390,260 | 2,152 |
| **Top 10 brands per category** | **224,941** | 165,319 |

Final dataset: Dog Food 95,424 reviews (16.6% negative), Cat Litter 64,603 (22.9%), Flea & Tick 64,914 (39.0%);
30 brands, 1,519 products.

**Data-quality fixes worth noting**
- *Category noise:* Amazon's "Litter" node also holds automatic litter boxes, pads and deodorizers; they were removed
  with title rules. Without this step PetSafe's litter would look like the worst in the category (3.49★); its litter
  alone rates 3.93★, and the self-cleaning box (2.26★) was dragging it down.
- *Brand labels:* the `store` field is occasionally wrong (a Seresto collar listed under "Synovi"); the product's own
  Brand attribute is used when the title starts with it. Spelling variants (FRONTLINE/Frontline, Dr. Elsey's/Dr.Elsey's) are merged.
  Purina Pro Plan and Purina ONE are kept separate (different product lines and price tiers).
- *Reproducibility:* deduplication uses a stable sort with tie-breakers, so every run returns the identical dataset.

## Method

```
raw JSONL (8.4 GB) ──► 01 product table ──► 02 stream & filter reviews ──► 03 clean, dedupe, top brands
                                                                                   │
            12 Tableau tables ◄── 10 key drivers ◄── 06 tag with codebook ◄── 04 EDA, 05 VADER
                    ▲                  │                    ▲
                    └── 11 charts ◄────┘          07–08 hand validation, 09 TF-IDF gap check
```

1. **Streaming extraction.** Instead of parsing every line, each raw line's `parent_asin` is pulled out with a byte
   search and only matching lines are JSON-parsed: all 16.8M lines are filtered in about 30 seconds with flat memory.
2. **Exploratory analysis** (`fig01`–`fig05`): J-shaped ratings (flea & tick: 32% of reviews are 1★), clear flea-season
   peaks in review volume every June–August, and negative reviews twice as long as positive ones (median 30 vs 16 words).
3. **Sentiment check** (`fig06`): VADER agrees with the star rating on 74% of reviews but calls 28% of 1★ reviews
   positive ("loved it for years **until** they changed the formula") and misreads domain language ("**killed** the
   fleas", "**no** bad smell"). Star ratings are therefore the sentiment ground truth: 1–2★ negative, 3★ neutral, 4–5★ positive.
4. **Codebook** ([`src/themes.py`](src/themes.py), [`docs/codebook.csv`](docs/codebook.csv)): a two-level frame of
   7 groups and 33 themes (22 pain points, 10 praise points, 1 context flag), each with a definition, scope, purchase-journey
   stage and regex rules. **Mask rules** blank out negations before matching (e.g. "no bad smell", "didn't kill fleas").
   The frame was built from 300 hand-read reviews (200 negative, 100 positive).
5. **Validation** (6 rounds, **490 hand-checked tags**, each round on a *fresh* random sample so rules are never scored
   on the sample they were tuned on):

   | Round | Sample | Precision (themes weighted equally) | Precision (weighted by theme frequency) |
   |---|---|---:|---:|
   | 1 | 100 tags, all themes | 76.0% | 82.8% |
   | 2 | 100 tags, all themes | 81.0% | 87.6% |
   | 3 | 100 tags, all themes | 79.0% | 84.6% |
   | 4 | 100 tags, all themes | 75.0% | 84.7% |
   | 5 | 70 tags, 7 weakest themes (after rework) | 62.9% | |
   | 6 | 20 tags, 2 new themes | 75.0% | |

   The decisive pattern is *where* a tag appears:

   | Tag | In a review whose tone matches | In a review with the opposite tone |
   |---|---:|---:|
   | Pain point | **86.4%** (in 1–3★, n=242) | 34.9% (in 4–5★, n=106) |
   | Praise point | **94.7%** (in 4–5★, n=113) | 41.2% (in 1–3★, n=17) |

   Pain-point prevalence is measured within negative reviews, so it rests on tags that are 86% precise. Errors
   concentrate in happy reviews (negations such as "doesn't get **tracked** all over", comparisons such as "my old brand
   was super **dusty**"); in the regression this noise biases effects toward zero, so key-driver estimates are conservative.
   Text-free validation labels: [`outputs/tables/validation_labels.csv`](outputs/tables/validation_labels.csv).
6. **Gap check** (`09`): TF-IDF on the negative reviews with no pain tag (16–26% by category before this step, 15–24% after) surfaced two missing themes,
   "wears off too soon" (flea & tick, litter) and "texture / kibble size" (dog food), plus Spanish-language reviews; these were added.
7. **Key driver analysis** (`10`): one logistic regression per category, `P(1–2★) ~ 33 theme flags + log(review length)`.
   Effects are reported as **average marginal effects** (percentage-point change in the chance of a 1–2★ review);
   "importance" = effect × share of reviews mentioning the theme.

   | Category | Reviews | AUC | Pseudo R² |
   |---|---:|---:|---:|
   | Dog Food | 95,424 | 0.907 | 0.395 |
   | Cat Litter | 64,603 | 0.842 | 0.254 |
   | Flea & Tick | 64,914 | 0.907 | 0.437 |

8. **Purchase journey** (`fig11`): pain points are mapped to Before purchase / Delivery & service / First use / Long-term.

## Limitations

- Online reviews over-represent strong experiences; Amazon reviewers are not all pet owners.
- Review volume thins out after March 2023 (likely collection timing), so trends use shares, not counts; 2023 covers Jan–Sep.
- Keyword rules miss sarcasm, comparisons and most non-English text, and are noisy in reviews of the opposite tone (see validation).
- Key-driver effects are associations within review text, not causal effects; news-reported incident data does not establish causation.
- Prices exist for only 31–73% of products (by category) and pack sizes vary, so price analysis is descriptive only.

## Repository structure

```
src/                 pipeline scripts, run in order (run_all.py), config.py, themes.py (codebook)
outputs/figures/     fig01–fig11 (PNG)
outputs/tables/      every number behind the charts, data funnel, model results, validation summary
outputs/tableau/     tidy tables for the dashboard + the packaged workbook (pet_owner_voc.twbx)
docs/                one-page findings (PDF + HTML source), codebook.csv
data/                raw / interim / processed (not committed)
```

## Reproduce

```bash
conda create -n petvoc python=3.11 -y && conda activate petvoc
pip install -r requirements.txt
python -c "import nltk; nltk.download('vader_lexicon')"
# Download the two raw files into data/raw/ (either source works):
#   https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/tree/main/raw  (review_categories/Pet_Supplies.jsonl,
#                                                                                    meta_categories/meta_Pet_Supplies.jsonl)
#   https://amazon-reviews-2023.github.io  (compressed .jsonl.gz versions)
python src/run_all.py      # ~5-10 minutes on a laptop
```

## Next steps

- Train a supervised classifier on the 490 hand-labelled tags (plus active learning) to fix negation and comparison errors.
- Use BERTopic to discover themes beyond the codebook, and compare.
- Product-level drill-down (e.g. which SKUs drive Pedigree's damaged-can complaints).

## Citation

Hou, Y., Li, J., He, Z., Yan, A., Chen, X., & McAuley, J. (2024). *Bridging Language and Items for Retrieval and
Recommendation.* arXiv:2403.03952.
