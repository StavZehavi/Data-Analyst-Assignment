"""
LinkedIn People Profiles - Question 4
SQL via SQLite. Full SQL in linkedin_senior_us.sql (PostgreSQL syntax).
"""

import sqlite3
import pandas as pd
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

INPUT_FILE = Path(__file__).parent.parent / "datasets" / "LinkedIn people profiles.csv"

COLS = ['id', 'name', 'city', 'country_code', 'position', 'about',
        'current_company_name', 'followers', 'connections', 'location']

# ── SQL (SQLite-compatible). PostgreSQL version in linkedin_senior_us.sql ─────

SQL_IMMEDIATE = """
SELECT COUNT(*) FROM profiles
WHERE (country_code = 'US'
       OR location LIKE '%United States' OR location LIKE '%USA')
  AND (position LIKE '%Director%'   OR position LIKE '%VP %'
       OR position LIKE '%Vice President%' OR position LIKE '%Chief%'
       OR position LIKE '%CEO%'     OR position LIKE '%CFO%'
       OR position LIKE '%CTO%'     OR position LIKE '%COO%'
       OR position LIKE '%CIO%'     OR position LIKE '%President%'
       OR position LIKE '%Head %'   OR position LIKE '%Principal%')"""

SQL_COMPLETENESS = """
SELECT
  COUNT(*) AS total,
  SUM(CASE WHEN name            != '' AND name            IS NOT NULL THEN 1 ELSE 0 END),
  SUM(CASE WHEN position        != '' AND position        IS NOT NULL THEN 1 ELSE 0 END),
  SUM(CASE WHEN current_company_name != '' AND current_company_name IS NOT NULL THEN 1 ELSE 0 END),
  SUM(CASE WHEN city            != '' AND city            IS NOT NULL THEN 1 ELSE 0 END),
  SUM(CASE WHEN followers       != '' AND followers       IS NOT NULL THEN 1 ELSE 0 END),
  SUM(CASE WHEN connections     != '' AND connections     IS NOT NULL THEN 1 ELSE 0 END),
  SUM(CASE WHEN about           != '' AND about           IS NOT NULL THEN 1 ELSE 0 END)
FROM profiles
WHERE (country_code = 'US'
       OR location LIKE '%United States' OR location LIKE '%USA')
  AND (position LIKE '%Director%'   OR position LIKE '%VP %'
       OR position LIKE '%Vice President%' OR position LIKE '%Chief%'
       OR position LIKE '%CEO%'     OR position LIKE '%CFO%'
       OR position LIKE '%CTO%'     OR position LIKE '%COO%'
       OR position LIKE '%CIO%'     OR position LIKE '%President%'
       OR position LIKE '%Head %'   OR position LIKE '%Principal%')"""

SQL_GAP = """
SELECT
  SUM(1)                                                         AS total_dataset,
  SUM(CASE WHEN country_code = 'US'
            OR location LIKE '%United States' OR location LIKE '%USA'
       THEN 1 ELSE 0 END)                                        AS us_all,
  -- Strict senior (C-suite, Director, Head, VP, Principal)
  SUM(CASE WHEN (country_code = 'US'
                 OR location LIKE '%United States' OR location LIKE '%USA')
            AND (position LIKE '%Director%'   OR position LIKE '%VP %'
                 OR position LIKE '%Vice President%' OR position LIKE '%Chief%'
                 OR position LIKE '%CEO%'     OR position LIKE '%CFO%'
                 OR position LIKE '%CTO%'     OR position LIKE '%COO%'
                 OR position LIKE '%CIO%'     OR position LIKE '%President%'
                 OR position LIKE '%Head %'   OR position LIKE '%Principal%')
       THEN 1 ELSE 0 END)                                        AS us_strict_senior,
  -- Broad senior (add Senior, Manager, Lead, Executive, Managing, Partner)
  SUM(CASE WHEN (country_code = 'US'
                 OR location LIKE '%United States' OR location LIKE '%USA')
            AND (position LIKE '%Director%'   OR position LIKE '%VP %'
                 OR position LIKE '%Vice President%' OR position LIKE '%Chief%'
                 OR position LIKE '%CEO%'     OR position LIKE '%CFO%'
                 OR position LIKE '%CTO%'     OR position LIKE '%COO%'
                 OR position LIKE '%CIO%'     OR position LIKE '%President%'
                 OR position LIKE '%Head %'   OR position LIKE '%Principal%'
                 OR position LIKE '%Senior%'  OR position LIKE '%Manager%'
                 OR position LIKE '%Lead%'    OR position LIKE '%Executive%'
                 OR position LIKE '%Managing%' OR position LIKE '%Partner%')
       THEN 1 ELSE 0 END)                                        AS us_broad_senior,
  -- Global strict senior (drop US filter)
  SUM(CASE WHEN position LIKE '%Director%'   OR position LIKE '%VP %'
            OR position LIKE '%Vice President%' OR position LIKE '%Chief%'
            OR position LIKE '%CEO%'     OR position LIKE '%CFO%'
            OR position LIKE '%CTO%'     OR position LIKE '%COO%'
            OR position LIKE '%CIO%'     OR position LIKE '%President%'
            OR position LIKE '%Head %'   OR position LIKE '%Principal%'
       THEN 1 ELSE 0 END)                                        AS global_strict_senior,
  -- Global broad senior
  SUM(CASE WHEN position LIKE '%Director%'   OR position LIKE '%VP %'
            OR position LIKE '%Vice President%' OR position LIKE '%Chief%'
            OR position LIKE '%CEO%'     OR position LIKE '%CFO%'
            OR position LIKE '%CTO%'     OR position LIKE '%COO%'
            OR position LIKE '%CIO%'     OR position LIKE '%President%'
            OR position LIKE '%Head %'   OR position LIKE '%Principal%'
            OR position LIKE '%Senior%'  OR position LIKE '%Manager%'
            OR position LIKE '%Lead%'    OR position LIKE '%Executive%'
            OR position LIKE '%Managing%' OR position LIKE '%Partner%'
       THEN 1 ELSE 0 END)                                        AS global_broad_senior
FROM profiles"""

# ── Main ──────────────────────────────────────────────────────────────────────

def run():
    print("=== LINKEDIN SENIOR US PROFILES - QUESTION 4 ===")
    print()

    print(f"Loading dataset ({len(COLS)} of 43 columns)...")
    df = pd.read_csv(INPUT_FILE, usecols=COLS, dtype=str)
    con = sqlite3.connect(":memory:")
    df.to_sql("profiles", con, index=False, if_exists="replace")
    print(f"  {len(df):,} records loaded")
    print()

    # ── Immediate query ────────────────────────────────────────────────────────
    print("IMMEDIATE QUERY (what you run the moment you get the Slack message)")
    print("-" * 60)
    print()
    print("  SQL (PostgreSQL syntax):")
    print("    SELECT name, position, current_company_name, city, followers, url")
    print("    FROM linkedin_people_profiles")
    print("    WHERE (country_code = 'US'")
    print("           OR location ILIKE '%United States' OR location ILIKE '%USA')")
    print("      AND (position ILIKE '%Director%'  OR position ILIKE '%VP %'")
    print("           OR position ILIKE '%Vice President%' OR position ILIKE '%Chief%'")
    print("           OR position ILIKE '%CEO%' OR position ILIKE '%CFO%'")
    print("           OR position ILIKE '%CTO%' OR position ILIKE '%COO%'")
    print("           OR position ILIKE '%CIO%' OR position ILIKE '%President%'")
    print("           OR position ILIKE '%Head %' OR position ILIKE '%Principal%')")
    print("    ORDER BY followers::INTEGER DESC NULLS LAST;")
    print()
    result = con.execute(SQL_IMMEDIATE).fetchone()[0]
    print(f"  >>> RESULT: {result:,} records <<<")
    print()

    # ── Stats for Sales Director ───────────────────────────────────────────────
    print("STATS FOR SALES DIRECTOR")
    print("-" * 60)
    total, n_name, n_pos, n_co, n_city, n_fol, n_con, n_about = \
        con.execute(SQL_COMPLETENESS).fetchone()

    print(f"  Record count : {total:,} US Senior+ profiles")
    print()
    print(f"  Data fields included and fill rate:")
    print(f"    Full name         : {n_name:>6,}  ({n_name/total*100:.0f}%)")
    print(f"    Current title     : {n_pos:>6,}  ({n_pos/total*100:.0f}%)")
    print(f"    Current company   : {n_co:>6,}   ({n_co/total*100:.0f}%)")
    print(f"    City              : {n_city:>6,}  ({n_city/total*100:.0f}%)")
    print(f"    Followers count   : {n_fol:>6,}  ({n_fol/total*100:.0f}%)")
    print(f"    Connections count : {n_con:>6,}  ({n_con/total*100:.0f}%)")
    print(f"    Bio / About       : {n_about:>6,}  ({n_about/total*100:.0f}%)")
    print()
    print(f"  Why these stats matter to a customer:")
    print(f"    Name + title + company = contact can be identified and outreached")
    print(f"    City = geographic targeting (state/metro campaigns)")
    print(f"    Followers/connections = influence score for account-based marketing")
    print(f"    Bio = enriches lead scoring and personalization")
    print()

    # ── Gap analysis ───────────────────────────────────────────────────────────
    print("GAP ANALYSIS: 12K DELIVERED vs 500K NEEDED")
    print("-" * 60)
    row = con.execute(SQL_GAP).fetchone()
    total_ds, us_all, us_strict, us_broad, gl_strict, gl_broad = row

    print(f"  Customer target                            :  500,000")
    print(f"  Delivered (US + strict senior)             : {us_strict:>7,}  <- what we sent")
    print()
    print(f"  What relaxing filters gives us:")
    print(f"    + Include Senior/Manager/Lead/Executive  : {us_broad:>7,}  (US, broad senior)")
    print(f"    + Remove US filter (global strict senior): {gl_strict:>7,}  (global, strict)")
    print(f"    + Remove US filter (global broad senior) : {gl_broad:>7,}  (global, broad)")
    print(f"    All US profiles (drop seniority entirely): {us_all:>7,}")
    print(f"    Entire dataset (no filters at all)       : {total_ds:>7,}")
    print()
    print(f"  Hard ceiling: {total_ds:,} records total in this dataset.")
    print(f"  500,000 is {500000 // total_ds}x the entire dataset. Cannot be reached by relaxing filters.")
    print(f"  This is a DATA COVERAGE problem, not a filter problem.")
    print()

    # ── What to tell Sales Director ────────────────────────────────────────────
    print("=" * 60)
    print("WHAT TO TELL THE SALES DIRECTOR")
    print("=" * 60)
    print(f"""
  We have {us_strict:,} US Senior+ profiles ready to deliver right now.
  The data includes name, title, company, city, bio, and follower count
  for {n_name/total*100:.0f}% of records - high quality for outreach and lead scoring.

  The 500,000 target is not achievable from this dataset:
  - Our full dataset has {total_ds:,} records total across all countries/levels.
  - Even removing all filters gives us only {total_ds:,} - 5x short of 500K.
  - This requires a new, larger scraping run targeting US LinkedIn profiles.

  Quick options to discuss with the customer:
    1. Deliver {us_strict:,} now (strict US Senior+) - high quality, immediate
    2. Deliver {us_broad:,} with broader senior definition (adds Senior Manager,
       Lead, Executive, Managing Partner) - same US focus, wider net
    3. Scope a new data collection to hit 500K - requires timeline discussion
""")
    print("=" * 60)

if __name__ == "__main__":
    run()
