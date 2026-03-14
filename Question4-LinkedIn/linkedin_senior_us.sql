-- ============================================================================
-- LinkedIn People Profiles - Question 4
-- PostgreSQL / Snowflake compatible
-- ============================================================================


-- ============================================================================
-- PART 1: The immediate query (run within 5 seconds of seeing the Slack message)
-- ============================================================================

SELECT
    name,
    position,
    current_company_name,
    city,
    country_code,
    followers,
    connections,
    about,
    url
FROM linkedin_people_profiles
WHERE (country_code = 'US'
       OR location ILIKE '%United States'
       OR location ILIKE '%USA')
  AND (position ILIKE '%Director%'
       OR position ILIKE '%VP %'
       OR position ILIKE '%Vice President%'
       OR position ILIKE '%Chief%'
       OR position ILIKE '%CEO%'
       OR position ILIKE '%CFO%'
       OR position ILIKE '%CTO%'
       OR position ILIKE '%COO%'
       OR position ILIKE '%CIO%'
       OR position ILIKE '%President%'
       OR position ILIKE '%Head %'
       OR position ILIKE '%Principal%')
ORDER BY followers::INTEGER DESC NULLS LAST;

-- Result: 12,997 records


-- ============================================================================
-- PART 2: Stats to prepare for the Sales Director (45-min prep)
-- ============================================================================

-- 2a. Data completeness — what fields are populated?
SELECT
    COUNT(*)                                                          AS total_records,
    SUM(CASE WHEN name IS NOT NULL AND name != ''
             THEN 1 ELSE 0 END)                                       AS has_name,
    SUM(CASE WHEN position IS NOT NULL AND position != ''
             THEN 1 ELSE 0 END)                                       AS has_title,
    SUM(CASE WHEN current_company_name IS NOT NULL
              AND current_company_name != ''
             THEN 1 ELSE 0 END)                                       AS has_company,
    SUM(CASE WHEN city IS NOT NULL AND city != ''
             THEN 1 ELSE 0 END)                                       AS has_city,
    SUM(CASE WHEN followers IS NOT NULL AND followers != ''
             THEN 1 ELSE 0 END)                                       AS has_followers,
    SUM(CASE WHEN connections IS NOT NULL AND connections != ''
             THEN 1 ELSE 0 END)                                       AS has_connections,
    SUM(CASE WHEN about IS NOT NULL AND about != ''
             THEN 1 ELSE 0 END)                                       AS has_bio
FROM linkedin_people_profiles
WHERE (country_code = 'US'
       OR location ILIKE '%United States' OR location ILIKE '%USA')
  AND (position ILIKE '%Director%' OR position ILIKE '%VP %'
       OR position ILIKE '%Vice President%' OR position ILIKE '%Chief%'
       OR position ILIKE '%CEO%' OR position ILIKE '%CFO%'
       OR position ILIKE '%CTO%' OR position ILIKE '%COO%'
       OR position ILIKE '%CIO%' OR position ILIKE '%President%'
       OR position ILIKE '%Head %' OR position ILIKE '%Principal%');

-- Result: 12,997 total | name=100% | title=100% | company=96% |
--         city=100% | followers=88% | connections=86% | bio=27%


-- 2b. Top titles in the delivered set
SELECT position, COUNT(*) AS cnt
FROM linkedin_people_profiles
WHERE (country_code = 'US'
       OR location ILIKE '%United States' OR location ILIKE '%USA')
  AND (position ILIKE '%Director%' OR position ILIKE '%VP %'
       OR position ILIKE '%Vice President%' OR position ILIKE '%Chief%'
       OR position ILIKE '%CEO%' OR position ILIKE '%CFO%'
       OR position ILIKE '%CTO%' OR position ILIKE '%COO%'
       OR position ILIKE '%CIO%' OR position ILIKE '%President%'
       OR position ILIKE '%Head %' OR position ILIKE '%Principal%')
GROUP BY position
ORDER BY cnt DESC
LIMIT 10;


-- 2c. Top companies (excluding self-employed / retired)
SELECT current_company_name, COUNT(*) AS cnt
FROM linkedin_people_profiles
WHERE (country_code = 'US'
       OR location ILIKE '%United States' OR location ILIKE '%USA')
  AND (position ILIKE '%Director%' OR position ILIKE '%VP %'
       OR position ILIKE '%Vice President%' OR position ILIKE '%Chief%'
       OR position ILIKE '%CEO%' OR position ILIKE '%CFO%'
       OR position ILIKE '%CTO%' OR position ILIKE '%COO%'
       OR position ILIKE '%CIO%' OR position ILIKE '%President%'
       OR position ILIKE '%Head %' OR position ILIKE '%Principal%')
  AND current_company_name NOT IN ('Self-employed','Freelance','Self Employed','Retired')
GROUP BY current_company_name
ORDER BY cnt DESC
LIMIT 10;


-- ============================================================================
-- PART 3: Gap analysis — 12K delivered vs 500K needed
-- ============================================================================

SELECT
    COUNT(*)                                                          AS total_dataset,

    -- US profiles (any seniority)
    SUM(CASE WHEN country_code = 'US'
              OR location ILIKE '%United States'
              OR location ILIKE '%USA'
             THEN 1 ELSE 0 END)                                       AS us_all,

    -- US strict senior (delivered)
    SUM(CASE WHEN (country_code = 'US'
                   OR location ILIKE '%United States' OR location ILIKE '%USA')
              AND (position ILIKE '%Director%' OR position ILIKE '%VP %'
                   OR position ILIKE '%Vice President%' OR position ILIKE '%Chief%'
                   OR position ILIKE '%CEO%' OR position ILIKE '%CFO%'
                   OR position ILIKE '%CTO%' OR position ILIKE '%COO%'
                   OR position ILIKE '%CIO%' OR position ILIKE '%President%'
                   OR position ILIKE '%Head %' OR position ILIKE '%Principal%')
             THEN 1 ELSE 0 END)                                       AS us_strict_senior,

    -- US broad senior (add Senior, Manager, Lead, Executive, Managing, Partner)
    SUM(CASE WHEN (country_code = 'US'
                   OR location ILIKE '%United States' OR location ILIKE '%USA')
              AND (position ILIKE '%Director%' OR position ILIKE '%VP %'
                   OR position ILIKE '%Vice President%' OR position ILIKE '%Chief%'
                   OR position ILIKE '%CEO%' OR position ILIKE '%CFO%'
                   OR position ILIKE '%CTO%' OR position ILIKE '%COO%'
                   OR position ILIKE '%CIO%' OR position ILIKE '%President%'
                   OR position ILIKE '%Head %' OR position ILIKE '%Principal%'
                   OR position ILIKE '%Senior%' OR position ILIKE '%Manager%'
                   OR position ILIKE '%Lead%' OR position ILIKE '%Executive%'
                   OR position ILIKE '%Managing%' OR position ILIKE '%Partner%')
             THEN 1 ELSE 0 END)                                       AS us_broad_senior,

    -- Global strict senior (drop US filter)
    SUM(CASE WHEN position ILIKE '%Director%' OR position ILIKE '%VP %'
              OR position ILIKE '%Vice President%' OR position ILIKE '%Chief%'
              OR position ILIKE '%CEO%' OR position ILIKE '%CFO%'
              OR position ILIKE '%CTO%' OR position ILIKE '%COO%'
              OR position ILIKE '%CIO%' OR position ILIKE '%President%'
              OR position ILIKE '%Head %' OR position ILIKE '%Principal%'
             THEN 1 ELSE 0 END)                                       AS global_strict_senior,

    -- Global broad senior
    SUM(CASE WHEN position ILIKE '%Director%' OR position ILIKE '%VP %'
              OR position ILIKE '%Vice President%' OR position ILIKE '%Chief%'
              OR position ILIKE '%CEO%' OR position ILIKE '%CFO%'
              OR position ILIKE '%CTO%' OR position ILIKE '%COO%'
              OR position ILIKE '%CIO%' OR position ILIKE '%President%'
              OR position ILIKE '%Head %' OR position ILIKE '%Principal%'
              OR position ILIKE '%Senior%' OR position ILIKE '%Manager%'
              OR position ILIKE '%Lead%' OR position ILIKE '%Executive%'
              OR position ILIKE '%Managing%' OR position ILIKE '%Partner%'
             THEN 1 ELSE 0 END)                                       AS global_broad_senior

FROM linkedin_people_profiles;

-- Result:
--   Customer target                            : 500,000
--   Delivered (US + strict senior)             :  12,997  <- sent
--   + Include Senior/Manager/Lead/Executive    :  34,241  (US, broad)
--   + Remove US filter (global strict senior)  :  15,954  (global, strict)
--   + Remove US filter (global broad senior)   :  40,467  (global, broad)
--   All US (drop seniority filter entirely)    :  59,475
--   Entire dataset (no filters)                : 100,000
--
--   500K is 5x the entire dataset.
--   This is a DATA COVERAGE problem — relaxing filters cannot close the gap.
--   A new scraping run targeting US LinkedIn profiles is required.
