-- ============================================================================
-- IHERB PRODUCTS - SNOWFLAKE DATA QUALITY CHECKS
-- ============================================================================
-- This SQL script provides reusable data quality validation checks for the
-- iHerb products dataset that would run daily in a Snowflake data warehouse.
-- ============================================================================

-- ============================================================================
-- 1. COMPLETENESS CHECKS
-- ============================================================================

-- 1.1 Missing critical fields check
SELECT 
    'Completeness Check - Missing Critical Fields' AS check_name,
    COUNT(*) AS total_records,
    SUM(CASE WHEN item_id IS NULL THEN 1 ELSE 0 END) AS missing_item_id,
    SUM(CASE WHEN title IS NULL THEN 1 ELSE 0 END) AS missing_title,
    SUM(CASE WHEN price IS NULL THEN 1 ELSE 0 END) AS missing_price,
    SUM(CASE WHEN url IS NULL THEN 1 ELSE 0 END) AS missing_url,
    SUM(CASE WHEN availability IS NULL THEN 1 ELSE 0 END) AS missing_availability,
    ROUND(100.0 * (COUNT(*) - SUM(CASE 
        WHEN item_id IS NULL OR title IS NULL OR price IS NULL 
             OR url IS NULL OR availability IS NULL THEN 1 
        ELSE 0 END)) / NULLIF(COUNT(*), 0), 2) AS completeness_pct,
    CURRENT_TIMESTAMP AS check_timestamp
FROM iherb_products;

-- 1.2 Records with all critical fields present
SELECT 
    COUNT(*) AS records_with_complete_data,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM iherb_products), 2) AS pct_complete
FROM iherb_products
WHERE item_id IS NOT NULL 
    AND title IS NOT NULL 
    AND price IS NOT NULL 
    AND url IS NOT NULL 
    AND availability IS NOT NULL;

-- ============================================================================
-- 2. CONSISTENCY CHECKS
-- ============================================================================

-- 2.1 Price format validation
SELECT 
    'Format Check - Price Format' AS check_name,
    COUNT(*) AS total_price_records,
    SUM(CASE WHEN price ~ '^\$[\d,]+\.?\d{0,2}$' THEN 1 ELSE 0 END) AS valid_prices,
    SUM(CASE WHEN price NOT ~ '^\$[\d,]+\.?\d{0,2}$' THEN 1 ELSE 0 END) AS invalid_prices,
    ROUND(100.0 * SUM(CASE WHEN price ~ '^\$[\d,]+\.?\d{0,2}$' THEN 1 ELSE 0 END) 
          / NULLIF(COUNT(*), 0), 2) AS price_format_validity_pct
FROM iherb_products
WHERE price IS NOT NULL;

-- 2.2 Availability value consistency
SELECT 
    'Consistency Check - Availability Values' AS check_name,
    availability,
    COUNT(*) AS record_count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM iherb_products), 2) AS pct_of_total,
    CASE 
        WHEN availability IN ('in_stock', 'out_of_stock', 'unknown', 'preorder') 
        THEN 'VALID'
        ELSE 'INVALID'
    END AS validity_status
FROM iherb_products
WHERE availability IS NOT NULL
GROUP BY availability
ORDER BY record_count DESC;

-- 2.3 URL format validation
SELECT 
    'Format Check - URL Format' AS check_name,
    COUNT(*) AS total_urls,
    SUM(CASE WHEN url LIKE 'https://www.iherb.com/%' THEN 1 ELSE 0 END) AS valid_urls,
    SUM(CASE WHEN url NOT LIKE 'https://www.iherb.com/%' THEN 1 ELSE 0 END) AS invalid_urls,
    ROUND(100.0 * SUM(CASE WHEN url LIKE 'https://www.iherb.com/%' THEN 1 ELSE 0 END) 
          / NULLIF(COUNT(*), 0), 2) AS url_format_validity_pct
FROM iherb_products
WHERE url IS NOT NULL;

-- ============================================================================
-- 3. ACCURACY CHECKS
-- ============================================================================

-- 3.1 Price logic validation (sale price should be <= regular price)
SELECT 
    'Accuracy Check - Price Logic' AS check_name,
    COUNT(*) AS records_with_both_prices,
    SUM(CASE WHEN TRY_CAST(REGEXP_SUBSTR(price, '\d+\.?\d*') AS FLOAT) >= 
             TRY_CAST(REGEXP_SUBSTR(sale_price, '\d+\.?\d*') AS FLOAT)
        THEN 1 ELSE 0 END) AS valid_price_logic,
    SUM(CASE WHEN TRY_CAST(REGEXP_SUBSTR(price, '\d+\.?\d*') AS FLOAT) < 
             TRY_CAST(REGEXP_SUBSTR(sale_price, '\d+\.?\d*') AS FLOAT)
        THEN 1 ELSE 0 END) AS invalid_price_logic,
    SUM(CASE WHEN TRY_CAST(REGEXP_SUBSTR(price, '\d+\.?\d*') AS FLOAT) IS NULL 
          OR TRY_CAST(REGEXP_SUBSTR(sale_price, '\d+\.?\d*') AS FLOAT) IS NULL
        THEN 1 ELSE 0 END) AS parse_errors
FROM iherb_products
WHERE price IS NOT NULL AND sale_price IS NOT NULL;

-- 3.2 Item ID and Variant ID consistency
SELECT 
    'Accuracy Check - ID Consistency' AS check_name,
    COUNT(*) AS total_records,
    SUM(CASE WHEN item_id IS NOT NULL AND variant_id IS NOT NULL THEN 1 ELSE 0 END) AS both_ids_present,
    SUM(CASE WHEN item_id IS NULL AND variant_id IS NOT NULL THEN 1 ELSE 0 END) AS only_variant_id,
    SUM(CASE WHEN item_id IS NOT NULL AND variant_id IS NULL THEN 1 ELSE 0 END) AS only_item_id,
    ROUND(100.0 * SUM(CASE WHEN item_id IS NOT NULL AND variant_id IS NOT NULL THEN 1 ELSE 0 END) 
          / NULLIF(COUNT(*), 0), 2) AS id_consistency_pct
FROM iherb_products;

-- 3.3 Timestamp validity
SELECT 
    'Accuracy Check - Timestamp Validity' AS check_name,
    COUNT(*) AS total_records,
    SUM(CASE WHEN TRY_TO_TIMESTAMP(timestamp) IS NOT NULL THEN 1 ELSE 0 END) AS valid_timestamps,
    SUM(CASE WHEN TRY_TO_TIMESTAMP(timestamp) IS NULL THEN 1 ELSE 0 END) AS invalid_timestamps,
    SUM(CASE WHEN TRY_TO_TIMESTAMP(timestamp) > CURRENT_TIMESTAMP THEN 1 ELSE 0 END) AS future_dated,
    MIN(TRY_TO_TIMESTAMP(timestamp)) AS oldest_record,
    MAX(TRY_TO_TIMESTAMP(timestamp)) AS newest_record,
    ROUND(100.0 * SUM(CASE WHEN TRY_TO_TIMESTAMP(timestamp) IS NOT NULL THEN 1 ELSE 0 END) 
          / NULLIF(COUNT(*), 0), 2) AS timestamp_validity_pct
FROM iherb_products;

-- ============================================================================
-- 4. FRESHNESS CHECKS
-- ============================================================================

-- 4.1 Data freshness assessment
SELECT 
    'Freshness Check - Data Age' AS check_name,
    COUNT(*) AS total_records,
    MAX(TRY_TO_TIMESTAMP(timestamp)) AS latest_record_date,
    DATEDIFF(day, MAX(TRY_TO_TIMESTAMP(timestamp)), CURRENT_TIMESTAMP) AS days_since_latest,
    SUM(CASE WHEN TRY_TO_TIMESTAMP(timestamp) >= CURRENT_TIMESTAMP - INTERVAL '1 day' THEN 1 ELSE 0 END) AS records_last_24h,
    SUM(CASE WHEN TRY_TO_TIMESTAMP(timestamp) >= CURRENT_TIMESTAMP - INTERVAL '7 days' THEN 1 ELSE 0 END) AS records_last_7_days,
    SUM(CASE WHEN TRY_TO_TIMESTAMP(timestamp) >= CURRENT_TIMESTAMP - INTERVAL '30 days' THEN 1 ELSE 0 END) AS records_last_30_days,
    ROUND(100.0 * SUM(CASE WHEN TRY_TO_TIMESTAMP(timestamp) >= CURRENT_TIMESTAMP - INTERVAL '1 day' THEN 1 ELSE 0 END) 
          / NULLIF(COUNT(*), 0), 2) AS freshness_pct_24h
FROM iherb_products;

-- ============================================================================
-- 5. DUPLICATE CHECKS
-- ============================================================================

-- 5.1 Duplicate item detection
SELECT 
    'Duplicate Check - Item Duplicates' AS check_name,
    COUNT(*) AS total_records,
    COUNT(DISTINCT item_id) AS unique_item_ids,
    SUM(CASE WHEN item_id IS NULL THEN 1 ELSE 0 END) AS null_item_ids,
    COUNT(*) - COUNT(DISTINCT item_id) AS duplicate_item_ids,
    ROUND(100.0 * (COUNT(*) - COUNT(DISTINCT item_id)) / NULLIF(COUNT(*), 0), 2) AS duplicate_pct
FROM iherb_products;

-- 5.2 URL duplicate detection
SELECT 
    'Duplicate Check - URL Duplicates' AS check_name,
    COUNT(*) AS total_records,
    COUNT(DISTINCT url) AS unique_urls,
    SUM(CASE WHEN url IS NULL THEN 1 ELSE 0 END) AS null_urls,
    COUNT(*) - COUNT(DISTINCT url) AS duplicate_urls,
    ROUND(100.0 * (COUNT(*) - COUNT(DISTINCT url)) / NULLIF(COUNT(*), 0), 2) AS duplicate_url_pct
FROM iherb_products;

-- 5.3 Detailed duplicate item list (top duplicates)
SELECT 
    item_id,
    COUNT(*) AS occurrence_count,
    LISTAGG(DISTINCT url, ' | ') WITHIN GROUP (ORDER BY url) AS urls,
    MAX(TRY_TO_TIMESTAMP(timestamp)) AS latest_occurrence
FROM iherb_products
WHERE item_id IS NOT NULL
GROUP BY item_id
HAVING COUNT(*) > 1
ORDER BY occurrence_count DESC
LIMIT 100;

-- ============================================================================
-- 6. COVERAGE CHECKS
-- ============================================================================

-- 6.1 Missing optional but important fields
SELECT 
    'Coverage Check - Optional Fields' AS check_name,
    COUNT(*) AS total_records,
    SUM(CASE WHEN sale_price IS NULL THEN 1 ELSE 0 END) AS missing_sale_price,
    SUM(CASE WHEN brand IS NULL THEN 1 ELSE 0 END) AS missing_brand,
    SUM(CASE WHEN availability_date IS NULL THEN 1 ELSE 0 END) AS missing_availability_date,
    SUM(CASE WHEN description IS NULL THEN 1 ELSE 0 END) AS missing_description,
    ROUND(100.0 * SUM(CASE WHEN sale_price IS NULL THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS pct_missing_sale_price,
    ROUND(100.0 * SUM(CASE WHEN brand IS NULL THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS pct_missing_brand
FROM iherb_products;

-- 6.2 Category data coverage
SELECT 
    'Coverage Check - Category Data' AS check_name,
    COUNT(*) AS total_records,
    SUM(CASE WHEN product_category IS NOT NULL THEN 1 ELSE 0 END) AS has_category,
    SUM(CASE WHEN category_tree IS NOT NULL THEN 1 ELSE 0 END) AS has_category_tree,
    SUM(CASE WHEN product_category IS NOT NULL AND category_tree IS NOT NULL THEN 1 ELSE 0 END) AS has_both,
    ROUND(100.0 * SUM(CASE WHEN product_category IS NOT NULL THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS category_coverage_pct
FROM iherb_products;

-- ============================================================================
-- 7. BRAND DISTRIBUTION ANALYSIS
-- ============================================================================

-- 7.1 Top brands by record count
SELECT 
    'Brand Distribution' AS check_name,
    brand,
    COUNT(*) AS record_count,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM iherb_products), 2) AS pct_of_total,
    MIN(TRY_TO_TIMESTAMP(timestamp)) AS first_scraped,
    MAX(TRY_TO_TIMESTAMP(timestamp)) AS last_scraped
FROM iherb_products
WHERE brand IS NOT NULL
GROUP BY brand
HAVING COUNT(*) >= 10
ORDER BY record_count DESC
LIMIT 20;

-- ============================================================================
-- 8. PRICING ANALYSIS
-- ============================================================================

-- 8.1 Price statistics and anomalies
SELECT 
    'Pricing Analysis' AS check_name,
    COUNT(*) AS total_records,
    SUM(CASE WHEN TRY_CAST(REGEXP_SUBSTR(price, '\d+\.?\d*') AS FLOAT) IS NOT NULL THEN 1 ELSE 0 END) AS parseable_prices,
    ROUND(MIN(TRY_CAST(REGEXP_SUBSTR(price, '\d+\.?\d*') AS FLOAT)), 2) AS min_price,
    ROUND(AVG(TRY_CAST(REGEXP_SUBSTR(price, '\d+\.?\d*') AS FLOAT)), 2) AS avg_price,
    ROUND(MAX(TRY_CAST(REGEXP_SUBSTR(price, '\d+\.?\d*') AS FLOAT)), 2) AS max_price,
    SUM(CASE WHEN TRY_CAST(REGEXP_SUBSTR(price, '\d+\.?\d*') AS FLOAT) > 1000 THEN 1 ELSE 0 END) AS prices_above_1000,
    SUM(CASE WHEN TRY_CAST(REGEXP_SUBSTR(price, '\d+\.?\d*') AS FLOAT) < 0.01 THEN 1 ELSE 0 END) AS prices_below_penny
FROM iherb_products;

-- ============================================================================
-- 9. DATA QUALITY SCORECARD
-- ============================================================================

-- 9.1 Overall quality metrics dashboard view
WITH metrics AS (
    SELECT 
        'Completeness' AS metric_category,
        ROUND(100.0 * SUM(CASE 
            WHEN item_id IS NOT NULL AND title IS NOT NULL AND price IS NOT NULL 
                 AND url IS NOT NULL AND availability IS NOT NULL THEN 1 
            ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS score
    FROM iherb_products
    UNION ALL
    SELECT 
        'Freshness' AS metric_category,
        ROUND(100.0 * SUM(CASE 
            WHEN TRY_TO_TIMESTAMP(timestamp) >= CURRENT_TIMESTAMP - INTERVAL '1 day' THEN 1 
            ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS score
    FROM iherb_products
    UNION ALL
    SELECT 
        'Uniqueness (Low Dupes)' AS metric_category,
        ROUND(100.0 * (1.0 - (COUNT(*) - COUNT(DISTINCT item_id)) / NULLIF(COUNT(*), 1.0)), 2) AS score
    FROM iherb_products
    UNION ALL
    SELECT 
        'Availability Coverage' AS metric_category,
        ROUND(100.0 * SUM(CASE WHEN availability IS NOT NULL THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS score
    FROM iherb_products
)
SELECT 
    metric_category,
    score AS score_pct,
    CASE 
        WHEN score >= 95 THEN '🟢 EXCELLENT'
        WHEN score >= 85 THEN '🟡 GOOD'
        WHEN score >= 70 THEN '🟠 FAIR'
        ELSE '🔴 POOR'
    END AS severity,
    CURRENT_TIMESTAMP AS check_timestamp
FROM metrics
ORDER BY score DESC;

-- ============================================================================
-- 10. DATA QUALITY FLAGS - RECORDS NEEDING REVIEW
-- ============================================================================

-- 10.1 Flag records with quality issues
SELECT 
    item_id,
    variant_id,
    url,
    title,
    ARRAY_CONSTRUCT(
        IFF(item_id IS NULL, 'Missing item_id', NULL),
        IFF(title IS NULL, 'Missing title', NULL),
        IFF(price IS NULL, 'Missing price', NULL),
        IFF(url IS NULL, 'Missing URL', NULL),
        IFF(availability IS NULL, 'Missing availability', NULL),
        IFF(availability NOT IN ('in_stock', 'out_of_stock', 'unknown', 'preorder'), 'Invalid availability value', NULL),
        IFF(availability_date IS NULL, 'Missing availability_date', NULL),
        IFF(sale_price IS NULL, 'Missing sale_price', NULL),
        IFF(TRY_TO_TIMESTAMP(timestamp) IS NULL, 'Invalid timestamp', NULL)
    ) FILTER (WHERE value IS NOT NULL) AS quality_issues,
    ARRAY_SIZE(ARRAY_CONSTRUCT(
        IFF(item_id IS NULL, 'Missing item_id', NULL),
        IFF(title IS NULL, 'Missing title', NULL),
        IFF(price IS NULL, 'Missing price', NULL),
        IFF(url IS NULL, 'Missing URL', NULL),
        IFF(availability IS NULL, 'Missing availability', NULL)
    ) FILTER (WHERE value IS NOT NULL)) AS critical_issue_count
FROM iherb_products
WHERE item_id IS NULL OR title IS NULL OR price IS NULL OR url IS NULL 
   OR availability IS NULL OR availability_date IS NULL
ORDER BY critical_issue_count DESC
LIMIT 1000;

-- ============================================================================
-- 11. TIME SERIES QUALITY TRACKING
-- ============================================================================

-- 11.1 Daily quality metrics for trend analysis
SELECT 
    DATE(TRY_TO_TIMESTAMP(timestamp)) AS scrape_date,
    COUNT(*) AS records_scraped,
    SUM(CASE WHEN item_id IS NOT NULL THEN 1 ELSE 0 END) AS records_with_item_id,
    SUM(CASE WHEN title IS NOT NULL THEN 1 ELSE 0 END) AS records_with_title,
    SUM(CASE WHEN price IS NOT NULL THEN 1 ELSE 0 END) AS records_with_price,
    ROUND(100.0 * SUM(CASE WHEN item_id IS NOT NULL AND title IS NOT NULL 
                             AND price IS NOT NULL THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS daily_completeness_pct
FROM iherb_products
WHERE TRY_TO_TIMESTAMP(timestamp) IS NOT NULL
GROUP BY DATE(TRY_TO_TIMESTAMP(timestamp))
ORDER BY scrape_date DESC;

-- ============================================================================
-- END OF VALIDATION QUERIES
-- ============================================================================
-- These queries can be scheduled as daily checks in Snowflake using Tasks/Alerts
-- to monitor data quality over time and trigger notifications on thresholds
-- ============================================================================
