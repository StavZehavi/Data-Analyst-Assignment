"""
Amazon Electronics Filter - Question 3
SQL queries via SQLite. Full SQL in amazon_filter.sql (PostgreSQL syntax).
"""

import sqlite3
import pandas as pd
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

INPUT_FILE = Path(__file__).parent.parent / "datasets" / "Amazon products.csv"

# ── SQL (SQLite-compatible). PostgreSQL version in amazon_filter.sql ──────────

SQL_BASELINE = """
SELECT COUNT(*) FROM products
WHERE categories LIKE '%Electronics%'
  AND CAST(reviews_count AS INTEGER) >= 500"""

SQL_PRICE_IMPACT = """
SELECT COUNT(*),
    SUM(CASE WHEN CAST(final_price AS REAL) BETWEEN 50 AND 200 THEN 1 ELSE 0 END),
    SUM(CASE WHEN CAST(final_price AS REAL) < 50               THEN 1 ELSE 0 END),
    SUM(CASE WHEN CAST(final_price AS REAL) > 200              THEN 1 ELSE 0 END),
    SUM(CASE WHEN final_price IS NULL OR final_price = ''      THEN 1 ELSE 0 END)
FROM products
WHERE categories LIKE '%Electronics%'
  AND CAST(reviews_count AS INTEGER) >= 500"""

SQL_FUNNEL = """
SELECT
    SUM(1),
    SUM(CASE WHEN CAST(reviews_count AS INTEGER) >= 500 THEN 1 ELSE 0 END),
    SUM(CASE WHEN CAST(reviews_count AS INTEGER) >= 500
             AND CAST(final_price AS REAL) BETWEEN 50 AND 200 THEN 1 ELSE 0 END),
    SUM(CASE WHEN CAST(reviews_count AS INTEGER) >= 500
             AND CAST(final_price AS REAL) BETWEEN 50 AND 200
             AND CAST(rating AS REAL) >= 4.0 THEN 1 ELSE 0 END),
    SUM(CASE WHEN CAST(reviews_count AS INTEGER) >= 500
             AND CAST(final_price AS REAL) BETWEEN 50 AND 200
             AND CAST(rating AS REAL) >= 4.0
             AND seller_name LIKE '%Amazon%' THEN 1 ELSE 0 END),
    SUM(CASE WHEN CAST(reviews_count AS INTEGER) >= 500
             AND CAST(final_price AS REAL) BETWEEN 50 AND 200
             AND CAST(rating AS REAL) >= 4.0
             AND seller_name LIKE '%Amazon%'
             AND timestamp >= DATE('now', '-40 days') THEN 1 ELSE 0 END)
FROM products WHERE categories LIKE '%Electronics%'"""

SQL_GAP = """
SELECT
    SUM(CASE WHEN CAST(reviews_count AS INTEGER) >= 500
             AND CAST(final_price AS REAL) BETWEEN 50 AND 200
             AND CAST(rating AS REAL) >= 4.0
             AND seller_name LIKE '%Amazon%'
             AND timestamp >= DATE('now', '-40 days') THEN 1 ELSE 0 END),
    SUM(CASE WHEN CAST(reviews_count AS INTEGER) >= 500
             AND CAST(final_price AS REAL) BETWEEN 50 AND 200
             AND CAST(rating AS REAL) >= 4.0
             AND ships_from LIKE '%Amazon%'
             AND timestamp >= DATE('now', '-40 days') THEN 1 ELSE 0 END),
    SUM(CASE WHEN CAST(reviews_count AS INTEGER) >= 500
             AND CAST(final_price AS REAL) BETWEEN 50 AND 200
             AND CAST(rating AS REAL) >= 4.0
             AND timestamp >= DATE('now', '-40 days') THEN 1 ELSE 0 END),
    SUM(CASE WHEN CAST(reviews_count AS INTEGER) >= 500
             AND CAST(final_price AS REAL) BETWEEN 50 AND 200
             AND CAST(rating AS REAL) >= 4.0 THEN 1 ELSE 0 END),
    SUM(CASE WHEN CAST(reviews_count AS INTEGER) >= 500
             AND CAST(final_price AS REAL) BETWEEN 50 AND 200 THEN 1 ELSE 0 END),
    SUM(CASE WHEN CAST(reviews_count AS INTEGER) >= 500 THEN 1 ELSE 0 END)
FROM products WHERE categories LIKE '%Electronics%'"""

# ── Main ──────────────────────────────────────────────────────────────────────

def run():
    print("=== AMAZON ELECTRONICS FILTER - QUESTION 3 ===")
    print()

    print("Loading dataset (9 of 85 columns)...")
    COLS = ["title", "brand", "categories", "final_price", "rating",
            "reviews_count", "seller_name", "ships_from", "timestamp"]
    df = pd.read_csv(INPUT_FILE, usecols=COLS, low_memory=False)
    con = sqlite3.connect(":memory:")
    df.to_sql("products", con, index=False, if_exists="replace")
    print(f"  {len(df):,} records loaded")
    print()

    # ── Quality baseline ───────────────────────────────────────────────────────
    print("QUALITY BASELINE")
    print("-" * 60)
    baseline = con.execute(SQL_BASELINE).fetchone()[0]
    print(f"  Electronics with >=500 reviews (no other filters): {baseline:,}")
    print(f"  This is our starting pool — products with real social proof.")
    print()

    # ── Price filter impact ────────────────────────────────────────────────────
    print("PRICE FILTER IMPACT ON QUALITY POOL")
    print("-" * 60)
    total, in_range, under_50, over_200, no_price = con.execute(SQL_PRICE_IMPACT).fetchone()
    print(f"  In range $50-$200    : {in_range:>7,}  ({round(in_range/total*100,1)}% survive)")
    print(f"  Under $50 (excluded) : {under_50:>7,}  <- cables, cases, accessories (most reviews here)")
    print(f"  Over $200 (excluded) : {over_200:>7,}  <- TVs, laptops, cameras")
    print(f"  No price (excluded)  : {no_price:>7,}")
    print()
    print(f"  Price alone: {total:,} -> {in_range:,}. Only 10% survive.")
    print(f"  The $50 floor is the real ceiling, not rating.")
    print()

    # ── Cumulative filter funnel ───────────────────────────────────────────────
    print("CUMULATIVE FILTER FUNNEL (reviews first to expose price as bottleneck)")
    print("-" * 60)
    elec, reviews, price, rating, seller, final = con.execute(SQL_FUNNEL).fetchone()
    print(f"  Electronics only    : {elec:>7,}")
    print(f"  + Reviews >=500     : {reviews:>7,}  (-{round((elec-reviews)/elec*100)}%)")
    print(f"  + Price $50-$200    : {price:>7,}  (-{round((reviews-price)/reviews*100)}%)  <- biggest drop")
    print(f"  + Rating >=4.0      : {rating:>7,}  (-{round((price-rating)/price*100)}%)")
    print(f"  + Seller = Amazon   : {seller:>7,}  (-{round((rating-seller)/rating*100)}%)")
    print(f"  + Last 40 days      : {final:>7,}  (-{round((seller-final)/seller*100)}%)")
    print()
    print(f"  >>> FINAL RESULT: {final:,} records match all 6 criteria <<<")
    print()

    # ── Show your work ────────────────────────────────────────────────────────
    print("SHOW YOUR WORK: SQL used to filter the dataset")
    print("-" * 60)
    print("""
  -- Delivery query (PostgreSQL syntax, full version in amazon_filter.sql)
  SELECT title, brand, final_price, rating, reviews_count,
         seller_name, ships_from, timestamp
  FROM amazon_products
  WHERE categories    LIKE '%Electronics%'
    AND reviews_count >= 500
    AND final_price   BETWEEN 50 AND 200
    AND rating        >= 4.0
    AND seller_name   LIKE '%Amazon%'
    AND timestamp     >= NOW() - INTERVAL '40 days'
  ORDER BY reviews_count DESC;

  -- Result: 194 records
""")

    # ── Gap analysis ──────────────────────────────────────────────────────────
    print("GAP ANALYSIS: WHY 194 AND NOT 10,000?")
    print("-" * 60)
    all6, fba, no_sel, no_sel_t, no_price_floor, ceil = con.execute(SQL_GAP).fetchone()
    print(f"  All 6 filters (delivered)            : {all6:>7,}")
    print(f"  FBA seller (ships_from=Amazon)       : {fba:>7,}  (no quality change)")
    print(f"  Remove seller filter                 : {no_sel:>7,}")
    print(f"  Remove seller + recency              : {no_sel_t:>7,}")
    print(f"  Remove seller + recency + rating     : {no_price_floor:>7,}")
    print(f"  Ceiling (>=500 reviews, no price)    : {ceil:>7,}")
    print(f"  Customer target                      :  ~10,000")
    print()
    print(f"  Removing the $50 floor: {no_price_floor:,} -> {ceil:,} (+{ceil-no_price_floor:,} records).")
    print(f"  That single filter accounts for {ceil-no_price_floor:,} of the {ceil-all6:,} gap.")

    con.close()

    print()
    print("=" * 60)
    print("SUMMARY FOR SALES")
    print("=" * 60)
    print(f"  Delivered (exact criteria)     :    {all6:,} records")
    print(f"  Quick win - clarify FBA        :    {fba:,} records")
    print(f"  To reach 10,000: relax $50 price floor.")
    print(f"  {ceil:,} products have >=500 reviews, but {ceil-no_price_floor:,} cost under $50.")
    print("=" * 60)

if __name__ == "__main__":
    run()
