-- ============================================================================
-- YouTube Dataset - Language Filtering by French, German, Dutch
-- Alternative: SQL Implementation (Snowflake/PostgreSQL compatible)
-- ============================================================================
-- 
-- PROBLEM: No explicit "language" column in dataset
-- SOLUTION: Use string pattern matching + length heuristics for language detection
-- 
-- Approach:
-- 1. French patterns: accents (é, è, ê, ù, ç, â), common words (de, et, le, la)
-- 2. German patterns: umlauts (ä, ö, ü, ß), common words (der, die, das, ein, von)
-- 3. Dutch patterns: common words (de, het, van, en, in), lowercase "de"
--
-- NOTE: This is a practical pattern-matching approach.
--       For production, use Python langdetect library (more accurate).
-- ============================================================================

-- ============================================================================
-- STEP 1: Create language detection function
-- ============================================================================

-- For Snowflake:
CREATE OR REPLACE FUNCTION detect_language_pattern(text VARCHAR, title VARCHAR)
RETURNS VARCHAR
AS
$$
DECLARE
    text_lower VARCHAR := LOWER(COALESCE(text, '') || ' ' || COALESCE(title, ''));
    french_score INTEGER := 0;
    german_score INTEGER := 0;
    dutch_score INTEGER := 0;
BEGIN
    
    -- French pattern scoring
    french_score := french_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, 'é', ''))) * 10;
    french_score := french_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, 'è', ''))) * 10;
    french_score := french_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, 'ê', ''))) * 10;
    french_score := french_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, ' de ', ''))) * 5;
    french_score := french_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, ' et ', ''))) * 5;
    french_score := french_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, ' le ', ''))) * 5;
    
    -- German pattern scoring  
    german_score := german_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, 'ä', ''))) * 10;
    german_score := german_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, 'ö', ''))) * 10;
    german_score := german_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, 'ü', ''))) * 10;
    german_score := german_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, 'ß', ''))) * 10;
    german_score := german_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, ' der ', ''))) * 5;
    german_score := german_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, ' von ', ''))) * 5;
    
    -- Dutch pattern scoring
    dutch_score := dutch_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, ' de ', ''))) * 3;
    dutch_score := dutch_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, ' het ', ''))) * 5;
    dutch_score := dutch_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, ' van ', ''))) * 3;
    dutch_score := dutch_score + (LENGTH(text_lower) - LENGTH(REPLACE(text_lower, ' te ', ''))) * 3;
    
    -- Return language with highest score
    IF french_score > german_score AND french_score > dutch_score AND french_score > 0 THEN
        RETURN 'fr';
    ELSIF german_score > french_score AND german_score > dutch_score AND german_score > 0 THEN
        RETURN 'de';
    ELSIF dutch_score > french_score AND dutch_score > german_score AND dutch_score > 0 THEN
        RETURN 'nl';
    ELSE
        RETURN NULL;
    END IF;
END;
$$
LANGUAGE plpgsql;


-- ============================================================================
-- STEP 2: Create main filtering query
-- ============================================================================

-- Simple approach: Filter by description + title analysis
SELECT
    url,
    title,
    youtuber,
    video_url,
    views,
    likes,
    description,
    num_comments,
    subscribers,
    date_posted,
    tags,
    -- Calculate confidence score based on text characteristics
    CASE
        WHEN LOWER(description) LIKE '%é%' OR LOWER(description) LIKE '%è%' 
          OR LOWER(description) LIKE '%français%'
          OR LOWER(description) LIKE '%france%' THEN 'fr'
        WHEN LOWER(description) LIKE '%ä%' OR LOWER(description) LIKE '%ü%'
          OR LOWER(description) LIKE '%deutsch%'
          OR LOWER(description) LIKE '%germany%' THEN 'de'
        WHEN LOWER(description) LIKE '%het %' OR LOWER(description) LIKE '%nederlands%'
          OR LOWER(description) LIKE '%holland%' THEN 'nl'
        ELSE NULL
    END AS detected_language,
    -- Estimated confidence (simplified - in production use Python)
    CASE
        WHEN LOWER(description) LIKE '%é%' OR LOWER(description) LIKE '%è%' 
          OR LOWER(description) LIKE '%français%' THEN 0.85
        WHEN LOWER(description) LIKE '%ä%' OR LOWER(description) LIKE '%ü%' 
          OR LOWER(description) LIKE '%deutsch%' THEN 0.80
        WHEN LOWER(description) LIKE '%het %' OR LOWER(description) LIKE '%nederlands%' THEN 0.75
        ELSE 0.0
    END AS language_confidence
FROM
    youtube_videos_raw
WHERE
    -- French filter
    (LOWER(description) LIKE '%é%' OR LOWER(description) LIKE '%è%' 
     OR LOWER(description) LIKE '%français%' OR LOWER(description) LIKE '%france%'
     OR LOWER(title) LIKE '%français%')
    OR
    -- German filter
    (LOWER(description) LIKE '%ä%' OR LOWER(description) LIKE '%ü%' 
     OR LOWER(description) LIKE '%deutsch%' OR LOWER(description) LIKE '%germany%'
     OR LOWER(title) LIKE '%deutsch%')
    OR
    -- Dutch filter
    (LOWER(description) LIKE '%het %' OR LOWER(description) LIKE '%nederlands%' 
     OR LOWER(description) LIKE '%holland%'
     OR LOWER(title) LIKE '%nederlands%')
ORDER BY
    detected_language,
    language_confidence DESC;


-- ============================================================================
-- ALTERNATIVE STEP 2: More sophisticated query (recommended)
-- Uses combined scoring approach
-- ============================================================================

WITH language_detection AS (
    SELECT
        url,
        title,
        description,
        youtuber,
        views,
        likes,
        -- Calculate French score
        (CASE WHEN LOWER(description) LIKE '%é%' THEN 20 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '%è%' THEN 20 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '%ê%' THEN 20 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '% de %' THEN 5 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '% et %' THEN 5 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '% le %' THEN 5 ELSE 0 END) AS french_score,
        
        -- Calculate German score
        (CASE WHEN LOWER(description) LIKE '%ä%' THEN 20 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '%ö%' THEN 20 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '%ü%' THEN 20 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '%ß%' THEN 20 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '% der %' THEN 5 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '% von %' THEN 5 ELSE 0 END) AS german_score,
        
        -- Calculate Dutch score
        (CASE WHEN LOWER(description) LIKE '% het %' THEN 15 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '% de %' THEN 3 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '% van %' THEN 5 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '% te %' THEN 3 ELSE 0 END +
         CASE WHEN LOWER(description) LIKE '%nederlands%' THEN 25 ELSE 0 END) AS dutch_score
    FROM
        youtube_videos_raw
    WHERE
        description IS NOT NULL AND description != ''
)
SELECT
    url,
    title,
    youtuber,
    description,
    views,
    likes,
    CASE
        WHEN french_score > german_score AND french_score > dutch_score 
             AND french_score > 0 THEN 'fr'
        WHEN german_score > french_score AND german_score > dutch_score 
             AND german_score > 0 THEN 'de'
        WHEN dutch_score > french_score AND dutch_score > german_score 
             AND dutch_score > 0 THEN 'nl'
        ELSE NULL
    END AS detected_language,
    ROUND(
        CASE
            WHEN french_score > german_score AND french_score > dutch_score 
                 AND french_score > 0 THEN 0.80 + (french_score / 100.0)
            WHEN german_score > french_score AND german_score > dutch_score 
                 AND german_score > 0 THEN 0.80 + (german_score / 100.0)
            WHEN dutch_score > french_score AND dutch_score > german_score 
                 AND dutch_score > 0 THEN 0.75 + (dutch_score / 100.0)
            ELSE 0.0
        END, 3) AS confidence_score
FROM
    language_detection
WHERE
    -- Only include if detected language is one of our targets
    (CASE
        WHEN french_score > german_score AND french_score > dutch_score 
             AND french_score > 0 THEN 'fr'
        WHEN german_score > french_score AND german_score > dutch_score 
             AND german_score > 0 THEN 'de'
        WHEN dutch_score > french_score AND dutch_score > german_score 
             AND dutch_score > 0 THEN 'nl'
        ELSE NULL
    END) IS NOT NULL
    AND
    -- Confidence threshold
    (CASE
        WHEN french_score > german_score AND french_score > dutch_score 
             AND french_score > 0 THEN french_score
        WHEN german_score > french_score AND german_score > dutch_score 
             AND german_score > 0 THEN german_score
        WHEN dutch_score > french_score AND dutch_score > german_score 
             AND dutch_score > 0 THEN dutch_score
        ELSE 0
    END) >= 15  -- Minimum score threshold
ORDER BY
    detected_language,
    confidence_score DESC;


-- ============================================================================
-- STEP 3: Export filtered dataset
-- ============================================================================

-- Save results to file
COPY (
    SELECT * FROM language_detection_results
)
TO 'youtube_filtered_french_german_dutch.csv'
WITH (FORMAT CSV, HEADER);


-- ============================================================================
-- VALIDATION QUERIES
-- ============================================================================

-- Check language distribution of filtered results
SELECT
    detected_language,
    COUNT(*) as count_videos,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER(), 1) as pct_of_filtered,
    ROUND(AVG(language_confidence), 3) as avg_confidence,
    MAX(language_confidence) as max_confidence
FROM
    language_detection_results
WHERE
    detected_language IS NOT NULL
GROUP BY
    detected_language
ORDER BY
    count_videos DESC;


-- Show sample records per language
SELECT TOP 3
    detected_language,
    title,
    SUBSTRING(description, 1, 100) as description_sample,
    language_confidence,
    views
FROM
    language_detection_results
WHERE
    detected_language = 'fr'
ORDER BY
    language_confidence DESC;

SELECT TOP 3
    detected_language,
    title,
    SUBSTRING(description, 1, 100) as description_sample,
    language_confidence,
    views
FROM
    language_detection_results
WHERE
    detected_language = 'de'
ORDER BY
    language_confidence DESC;

SELECT TOP 3
    detected_language,
    title,
    SUBSTRING(description, 1, 100) as description_sample,
    language_confidence,
    views
FROM
    language_detection_results
WHERE
    detected_language = 'nl'
ORDER BY
    language_confidence DESC;
