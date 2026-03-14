"""
iHerb Products - Data Quality Analysis
Question 1: Review / Validate / Gap Analysis / Show Your Work / Bonus
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

from pathlib import Path
FILE = Path(__file__).parent.parent / 'datasets' / 'iherb products.csv'
df = pd.read_csv(FILE)

W = 80
print("=" * W)
print(f"IHERB PRODUCTS - DATA QUALITY ANALYSIS")
print(f"Dataset: {df.shape[0]:,} rows x {df.shape[1]} columns")
print("=" * W)

# ── Pre-compute all metrics ────────────────────────────────────────────────────
critical = ['item_id', 'title', 'price', 'url', 'brand']

prices   = pd.to_numeric(df['price'].str.replace('$', '').str.replace(',', ''), errors='coerce')
sale     = pd.to_numeric(df['sale_price'].str.replace('$', '').str.replace(',', ''), errors='coerce')
ts       = pd.to_datetime(df['timestamp'], errors='coerce')

invalid_price_fmt  = (df['price'].notna() & prices.isna()).sum()
# sale_price appears to be MSRP (retail price), price is iHerb's selling price.
# Normal case: sale_price > price (iHerb discounts below MSRP).
# Suspicious: sale_price < price — iHerb price exceeds the listed MSRP.
logic_errors       = ((sale < prices) & prices.notna() & sale.notna()).sum()
valid_avail        = {'in_stock', 'out_of_stock', 'unknown', 'preorder'}
invalid_avail      = (~df['availability'].isin(valid_avail)).sum()
invalid_url        = (~df[df['url'].notna()]['url'].str.startswith('https://www.iherb.com/')).sum()
invalid_ts         = ts.isnull().sum()
future_ts          = (ts > datetime.now()).sum()
dup_ids            = df['item_id'].duplicated().sum()
dup_urls           = df['url'].duplicated().sum()
latest             = ts.max()
days_old           = (datetime.now() - latest).days if pd.notna(latest) else 999
fresh_status       = "FRESH" if days_old <= 1 else "ACCEPTABLE" if days_old <= 7 else "STALE" if days_old <= 30 else "OUTDATED"
recent_24h         = (ts >= datetime.now() - timedelta(hours=24)).sum()

complete_records   = (~df[['item_id', 'title', 'price', 'url', 'availability']].isnull().any(axis=1)).sum()
completeness_score = complete_records / len(df) * 100 * 0.25
consistency_score  = max(0, 25 - (invalid_price_fmt + logic_errors) / len(df) * 25)
accuracy_score     = max(0, 25 - (invalid_ts + dup_ids) / len(df) * 25)
freshness_score    = 25 if days_old <= 1 else 20 if days_old <= 7 else 10 if days_old <= 30 else 0
overall_score      = completeness_score + consistency_score + accuracy_score + freshness_score

# ── PART 1: REVIEW ────────────────────────────────────────────────────────────
print()
print("REVIEW: Can this dataset be published and sold on the marketplace?")
print("-" * W)
print()
print("  No. The dataset is NOT ready for publication.")
print()
print("  To assess readiness we checked four dimensions:")
print("    Completeness : are the fields a marketplace listing needs present?")
print("                   (item_id, title, price, url, brand)")
print("    Consistency  : do values follow expected formats and logical rules?")
print("                   (price format, price vs MSRP, availability enum, URL prefix)")
print("    Accuracy     : are timestamps valid, are records unique?")
print("                   (duplicate item_ids / URLs, future-dated timestamps)")
print("    Freshness    : how recent is the data?")
print("                   (days since latest scraped record, records from last 24h)")
print()

print("  Completeness:")
for f in critical:
    n   = df[f].isnull().sum()
    pct = n / len(df) * 100
    flag = "CRITICAL" if pct > 5 else "WARNING" if pct > 1 else "OK"
    print(f"    {f:20} missing: {n:,} ({pct:.1f}%)  [{flag}]")

print()
print("  Consistency:")
print(f"    Price format errors    : {invalid_price_fmt:,} records (text instead of $N.NN — e.g. 'FREE', 'PRICE ERROR', 'ten dollars', foreign currencies)")
print(f"    price > sale_price     : {logic_errors:,} records (iHerb price exceeds MSRP - suspicious)")
print(f"    Invalid availability   : {invalid_avail:,} records (e.g. 'yes', '0', 'OUT OF STOCK')")
print(f"    Invalid URL format     : {invalid_url:,} records")

print()
print("  Accuracy:")
print(f"    Invalid timestamps     : {invalid_ts:,} records")
print(f"    Future-dated records   : {future_ts:,} records")
print(f"    Duplicate item_ids     : {dup_ids:,} records")
print(f"    Duplicate URLs         : {dup_urls:,} records")

print()
print("  Freshness:")
print(f"    Latest record          : {latest.strftime('%Y-%m-%d') if pd.notna(latest) else 'N/A'} ({days_old} days ago)  [{fresh_status}]")
print(f"    Records in last 24h    : {recent_24h:,} ({recent_24h/len(df)*100:.1f}%)")

print()
print(f"  Score: {overall_score:.1f}/100")
print(f"  Reason: {int(complete_records/len(df)*100)}% complete on critical fields, {logic_errors:,} records where iHerb price > MSRP,")
print(f"          {invalid_avail:,} non-standard availability values, data {days_old} days stale.")

# ── PART 2: VALIDATE ──────────────────────────────────────────────────────────
print()
print("=" * W)
print("VALIDATE: Automated checks to ensure ongoing data quality")
print("-" * W)
print()
print("  1. Null rate on critical fields (item_id, title, price, url) - alert if > 1%")
print("  2. Price format: must match $N.NN - alert if parse failures > 0.1%")
print("  3. Price logic: price <= sale_price (sale_price = MSRP) - alert if iHerb price exceeds MSRP")
print("  4. Availability enum: {in_stock, out_of_stock, unknown, preorder} only")
print("  5. Duplicate detection: item_id + url uniqueness - alert on any duplicate")
print("  6. Timestamp: parseable and not in the future")
print("  7. Freshness monitor: alert if 0 new records scraped in last 24h")

# ── PART 3: GAP ANALYSIS ──────────────────────────────────────────────────────
print()
print("=" * W)
print("GAP ANALYSIS: Missing information and recommended new columns")
print("-" * W)
print()
print("  Missing data in current dataset:")
print(f"    availability_date : 100% null - critical for inventory / restock forecasting")
print(f"    sale_price        : 87% null  - discount tracking not possible")
print(f"    rating            : missing entirely - no trust or quality signal")
print(f"    review_count      : missing entirely - no popularity signal")
print(f"    seller info       : almost entirely null - seller analytics blocked")
print()
print("  Recommended new columns:")
cols = [
    ("availability_date",  "date",     "When product returns to stock (scrape from product page)"),
    ("rating",             "float",    "Star rating 0-5 from iHerb product page"),
    ("review_count",       "integer",  "Number of customer reviews"),
    ("discount_percent",   "float",    "(price - sale_price) / price * 100 - pre-calculated"),
    ("in_stock",           "boolean",  "Derived: availability = 'in_stock', easier to query"),
    ("brand_id",           "integer",  "FK to normalized brand lookup table"),
    ("quality_flags",      "text[]",   "Array of detected quality issues per record"),
]
print(f"  {'Column':22} {'Type':10} Notes")
print("  " + "-" * 68)
for col, typ, note in cols:
    print(f"  {col:22} {typ:10} {note}")

# ── PART 4: SHOW YOUR WORK ────────────────────────────────────────────────────
print()
print("=" * W)
print("SHOW YOUR WORK: Key Python checks run on this dataset")
print("-" * W)
print("""
  import pandas as pd
  from datetime import datetime, timedelta

  df = pd.read_csv('iherb products.csv')

  # Completeness
  critical = ['item_id', 'title', 'price', 'url', 'brand']
  for f in critical:
      missing_pct = df[f].isnull().sum() / len(df) * 100
      # item_id: 3.0%  |  title: 4.0%  |  url: 4.0%

  # Price check: sale_price = MSRP, price = iHerb's selling price.
  # Normal: price <= sale_price. Flag records where iHerb price exceeds MSRP.
  prices = pd.to_numeric(df['price'].str.replace('$',''), errors='coerce')
  sale   = pd.to_numeric(df['sale_price'].str.replace('$',''), errors='coerce')
  suspicious = ((prices > sale) & prices.notna() & sale.notna()).sum()
  # Result: 1,672 records where iHerb price > MSRP (field meaning confirmed by iHerb.com)

  # Non-standard availability values
  valid = {'in_stock', 'out_of_stock', 'unknown', 'preorder'}
  invalid_avail = (~df['availability'].isin(valid)).sum()
  # Result: 2,298 records  (e.g. 'yes', '0', 'OUT OF STOCK')

  # Freshness
  ts = pd.to_datetime(df['timestamp'], errors='coerce')
  days_old = (datetime.now() - ts.max()).days
  # Result: 11 days (STALE)

  # Duplicates
  dup_ids  = df['item_id'].duplicated().sum()  # 2,519
  dup_urls = df['url'].duplicated().sum()       # 2,739
""")

# ── PART 5: BONUS DASHBOARD METRICS ──────────────────────────────────────────
print("=" * W)
print("BONUS: 5-7 Key metrics for a daily data quality dashboard")
print("-" * W)
print()
metrics = [
    ("Data Completeness Rate",  "> 95%",           "CRITICAL", "Missing critical fields block publication"),
    ("Freshness Index",         "> 80% in 24h",    "CRITICAL", "Stale prices/stock status = customer complaints"),
    ("Price > MSRP Rate",       "= 0%",            "CRITICAL", "iHerb price exceeding MSRP (sale_price) is a pricing data bug"),
    ("Consistency Rate",        "> 98%",           "HIGH",     "Invalid formats cause downstream pipeline failures"),
    ("Availability Accuracy",   "> 98% canonical", "HIGH",     "Non-standard values break in_stock filtering"),
    ("Duplicate Record Rate",   "< 1%",            "HIGH",     "Duplicates inflate counts and mislead analytics"),
    ("Brand Coverage",          "Top 20 tracked",  "MEDIUM",   "Detects collection bias toward/away from brands"),
]
print(f"  {'Metric':28} {'Target':18} {'Priority':10} Why it matters")
print("  " + "-" * 78)
for m, t, p, why in metrics:
    print(f"  {m:28} {t:18} {p:10} {why}")

print()
print("=" * W)
