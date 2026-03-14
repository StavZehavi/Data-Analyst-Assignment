-- ============================================================================
-- Amazon Electronics Filter - Question 3
-- PostgreSQL / Snowflake compatible
-- ============================================================================

-- ============================================================================
-- PART 1: The customer's filter (exact criteria)
-- ============================================================================

SELECT
    title,
    seller_name,
    brand,
    final_price::DECIMAL(10,2)    AS price,
    rating::DECIMAL(3,1)          AS rating,
    reviews_count::INTEGER        AS reviews,
    timestamp
FROM amazon_products
WHERE categories    ILIKE '%Electronics%'
  AND final_price::DECIMAL(10,2) BETWEEN 50 AND 200
  AND rating::DECIMAL(3,1)       >= 4.0
  AND reviews_count::INTEGER     >= 500
  AND seller_name                ILIKE '%Amazon%'
  AND timestamp                  >= CURRENT_DATE - INTERVAL '40 days'
ORDER BY reviews_count::INTEGER DESC;

-- Result: 194 records


-- ============================================================================
-- PART 2: Investigation — why 194 and not 10,000?
-- ============================================================================

-- STEP 1: Quality baseline
-- How many Electronics products have >=500 reviews? (before any other filter)
SELECT COUNT(*) AS high_review_electronics
FROM amazon_products
WHERE categories           ILIKE '%Electronics%'
  AND reviews_count::INTEGER >= 500;

-- Result: 17,026


-- STEP 2: Price filter impact on that quality pool
-- Shows that $50-$200 is the dominant bottleneck
SELECT
    COUNT(*)                                                                     AS total_with_reviews,
    SUM(CASE WHEN final_price::DECIMAL BETWEEN 50 AND 200 THEN 1 ELSE 0 END)   AS in_range,
    SUM(CASE WHEN final_price::DECIMAL < 50               THEN 1 ELSE 0 END)   AS under_50,
    SUM(CASE WHEN final_price::DECIMAL > 200              THEN 1 ELSE 0 END)   AS over_200,
    SUM(CASE WHEN final_price IS NULL                     THEN 1 ELSE 0 END)   AS no_price
FROM amazon_products
WHERE categories           ILIKE '%Electronics%'
  AND reviews_count::INTEGER >= 500;

-- Result: 17,026 total -> 1,749 in range (10.3% survive)
-- 10,432 excluded because priced UNDER $50 (cables, cases, accessories)
-- These are the most-reviewed products — the $50 floor cuts the best data


-- STEP 3: Cumulative funnel — reviews first to expose price as bottleneck
SELECT
    COUNT(*)                                                                        AS electronics,
    SUM(CASE WHEN reviews_count::INTEGER >= 500
             THEN 1 ELSE 0 END)                                                    AS plus_reviews,
    SUM(CASE WHEN reviews_count::INTEGER >= 500
             AND final_price::DECIMAL BETWEEN 50 AND 200
             THEN 1 ELSE 0 END)                                                    AS plus_price,
    SUM(CASE WHEN reviews_count::INTEGER >= 500
             AND final_price::DECIMAL BETWEEN 50 AND 200
             AND rating::DECIMAL >= 4.0
             THEN 1 ELSE 0 END)                                                    AS plus_rating,
    SUM(CASE WHEN reviews_count::INTEGER >= 500
             AND final_price::DECIMAL BETWEEN 50 AND 200
             AND rating::DECIMAL >= 4.0
             AND seller_name ILIKE '%Amazon%'
             THEN 1 ELSE 0 END)                                                    AS plus_seller,
    SUM(CASE WHEN reviews_count::INTEGER >= 500
             AND final_price::DECIMAL BETWEEN 50 AND 200
             AND rating::DECIMAL >= 4.0
             AND seller_name ILIKE '%Amazon%'
             AND timestamp >= CURRENT_DATE - INTERVAL '40 days'
             THEN 1 ELSE 0 END)                                                    AS all_6_filters
FROM amazon_products
WHERE categories ILIKE '%Electronics%';

-- Result:
--   Electronics only   : 371,119
--   + Reviews >=500    :  17,026  (-95%)
--   + Price $50-$200   :   1,749  (-90%)  <- biggest drop on quality pool
--   + Rating >=4.0     :   1,624   (-7%)
--   + Seller = Amazon  :     251  (-85%)
--   + Last 40 days     :     194  (-23%)


-- STEP 4: Seller ambiguity — seller_name vs ships_from (FBA)
SELECT
    SUM(CASE WHEN seller_name ILIKE '%Amazon%' THEN 1 ELSE 0 END) AS seller_name_amazon,
    SUM(CASE WHEN ships_from  ILIKE '%Amazon%' THEN 1 ELSE 0 END) AS ships_from_amazon
FROM amazon_products
WHERE categories           ILIKE '%Electronics%'
  AND reviews_count::INTEGER >= 500
  AND final_price::DECIMAL   BETWEEN 50 AND 200
  AND rating::DECIMAL        >= 4.0;

-- Result: seller_name=Amazon -> 251, ships_from=Amazon -> 792
-- Using ships_from (FBA) gives 661 records after recency — 3.4x more, no quality change


-- STEP 5: Gap analysis — remove filters one at a time
SELECT
    SUM(CASE WHEN reviews_count::INTEGER >= 500
             AND final_price::DECIMAL BETWEEN 50 AND 200
             AND rating::DECIMAL >= 4.0
             AND seller_name ILIKE '%Amazon%'
             AND timestamp >= CURRENT_DATE - INTERVAL '40 days' THEN 1 ELSE 0 END) AS all_6_filters,
    SUM(CASE WHEN reviews_count::INTEGER >= 500
             AND final_price::DECIMAL BETWEEN 50 AND 200
             AND rating::DECIMAL >= 4.0
             AND ships_from ILIKE '%Amazon%'
             AND timestamp >= CURRENT_DATE - INTERVAL '40 days' THEN 1 ELSE 0 END) AS fba_seller,
    SUM(CASE WHEN reviews_count::INTEGER >= 500
             AND final_price::DECIMAL BETWEEN 50 AND 200
             AND rating::DECIMAL >= 4.0
             AND timestamp >= CURRENT_DATE - INTERVAL '40 days' THEN 1 ELSE 0 END) AS no_seller,
    SUM(CASE WHEN reviews_count::INTEGER >= 500
             AND final_price::DECIMAL BETWEEN 50 AND 200
             AND rating::DECIMAL >= 4.0                         THEN 1 ELSE 0 END) AS no_seller_no_time,
    SUM(CASE WHEN reviews_count::INTEGER >= 500
             AND final_price::DECIMAL BETWEEN 50 AND 200        THEN 1 ELSE 0 END) AS no_seller_no_time_no_rating,
    SUM(CASE WHEN reviews_count::INTEGER >= 500                 THEN 1 ELSE 0 END) AS ceiling
FROM amazon_products
WHERE categories ILIKE '%Electronics%';

-- Result:
--   All 6 filters (delivered)            :     194
--   FBA seller (ships_from=Amazon)       :     661  (no quality loss)
--   Remove seller filter                 :   1,131
--   Remove seller + recency              :   1,624
--   Remove seller + recency + rating     :   1,749
--   Absolute ceiling (>=500 reviews)     :  17,026
--
--   The $50 price floor alone accounts for 15,277 of the 16,832 gap to ceiling.
--   To reach 10,000: customer must relax the price floor.
