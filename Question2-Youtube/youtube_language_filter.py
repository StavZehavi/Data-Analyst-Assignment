"""
YouTube Dataset Language Filter
Task: Extract videos in French, German, and Dutch from mixed-language YouTube dataset
Decision: Use title + description for language detection (no explicit language field)
"""

import pandas as pd
import numpy as np
from langdetect import detect, detect_langs, LangDetectException
import warnings
warnings.filterwarnings('ignore')

# ============================================================================
# CONFIGURATION
# ============================================================================

INPUT_FILE = "datasets/Youtube - Videos posts.csv"
OUTPUT_FILE = "Question2-Youtube/youtube_filtered_french_german_dutch.csv"
CONFIDENCE_THRESHOLD = 0.80  # 80% confidence required
TARGET_LANGUAGES = ['fr', 'de', 'nl']  # French, German, Dutch

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def detect_language_with_confidence(text, field_name='description'):
    """
    Detect language from text using langdetect library
    Returns: (language_code, confidence_score)
    """
    if pd.isna(text) or text.strip() == "":
        return None, 0.0
    
    try:
        # Get all probabilities
        lang_probs = detect_langs(str(text)[:500])  # Use first 500 chars for speed
        
        # Find highest probability
        if lang_probs:
            top_lang = lang_probs[0]
            return top_lang.lang, top_lang.prob
    except LangDetectException:
        return None, 0.0
    
    return None, 0.0


def classify_video_language(row):
    """
    Classify video language using title + description
    
    Priority:
    1. Primary: description (longest, most reliable text)
    2. Secondary: title (confirmation)
    """
    
    description = row.get('description', '')
    title = row.get('title', '')
    
    # Detect language from description (primary source)
    desc_lang, desc_conf = detect_language_with_confidence(description)
    
    # Detect language from title (secondary source)
    title_lang, title_conf = detect_language_with_confidence(title)
    
    # Decision logic:
    # If description has high confidence, use it
    if desc_conf >= CONFIDENCE_THRESHOLD:
        return desc_lang, desc_conf, 'description'
    
    # If title has high confidence AND matches description, use it
    if title_conf >= CONFIDENCE_THRESHOLD and title_lang == desc_lang:
        return title_lang, title_conf, 'title'
    
    # If both texts detected but low confidence, return highest
    if desc_conf > title_conf:
        return desc_lang, desc_conf, 'description'
    else:
        return title_lang, title_conf, 'title'


def should_include_video(detected_lang, confidence):
    """
    Determine if video meets filtering criteria
    Returns: Boolean
    """
    # Must meet confidence threshold
    if confidence < CONFIDENCE_THRESHOLD:
        return False
    
    # Must be one of target languages
    if detected_lang not in TARGET_LANGUAGES:
        return False
    
    return True


# ============================================================================
# MAIN PROCESSING
# ============================================================================

def filter_youtube_by_language():
    """
    Main function to filter YouTube dataset by language
    """
    
    print("=" * 70)
    print("YOUTUBE DATASET - LANGUAGE FILTERING")
    print("=" * 70)
    
    # Load dataset
    print(f"\n1. Loading dataset from {INPUT_FILE}...")
    df = pd.read_csv(INPUT_FILE)
    print(f"   [OK] Loaded: {len(df):,} records")
    print(f"   [OK] Columns: {len(df.columns)}")
    
    # Detect language for each video
    print(f"\n2. Detecting languages (target: {', '.join(TARGET_LANGUAGES.upper())})")
    print(f"   Detection method: title + description analysis")
    print(f"   Confidence threshold: {CONFIDENCE_THRESHOLD*100:.0f}%")
    print("   Processing... (this may take 1-2 minutes)")
    
    languages = []
    confidences = []
    sources = []
    
    for idx, row in df.iterrows():
        if (idx + 1) % 10000 == 0:
            print(f"   -> Processed {idx + 1:,} / {len(df):,} records...")
        
        lang, conf, source = classify_video_language(row)
        languages.append(lang)
        confidences.append(conf)
        sources.append(source)
    
    print(f"   [OK] Language detection complete")
    
    # Add detected languages to dataframe
    df['detected_language'] = languages
    df['language_confidence'] = confidences
    df['detection_source'] = sources
    
    # Filter by target languages
    print(f"\n3. Filtering by target languages...")
    filtered_mask = df.apply(
        lambda row: should_include_video(row['detected_language'], row['language_confidence']),
        axis=1
    )
    
    df_filtered = df[filtered_mask].copy()
    
    print(f"   [OK] Records passing criteria: {len(df_filtered):,} / {len(df):,}")
    print(f"   [OK] Filtering efficiency: {len(df_filtered)/len(df)*100:.1f}%")
    
    # Statistics
    print(f"\n4. Language breakdown of filtered records:")
    lang_counts = df_filtered['detected_language'].value_counts()
    for lang in TARGET_LANGUAGES:
        count = lang_counts.get(lang, 0)
        pct = count / len(df_filtered) * 100 if len(df_filtered) > 0 else 0
        print(f"   - {lang.upper()}: {count:,} videos ({pct:.1f}%)")
    
    # Confidence distribution
    print(f"\n5. Confidence score distribution:")
    print(f"   - Mean confidence: {df_filtered['language_confidence'].mean():.3f}")
    print(f"   - Min confidence: {df_filtered['language_confidence'].min():.3f}")
    print(f"   - Max confidence: {df_filtered['language_confidence'].max():.3f}")
    
    # Save filtered dataset
    print(f"\n6. Saving filtered dataset...")
    
    # Select relevant columns
    columns_to_save = [
        'url', 'title', 'youtuber', 'video_url', 'views', 'likes',
        'description', 'num_comments', 'subscribers', 'date_posted',
        'tags', 'detected_language', 'language_confidence', 'detection_source'
    ]
    
    df_output = df_filtered[columns_to_save]
    df_output.to_csv(OUTPUT_FILE, index=False)
    
    print(f"   [OK] Saved to: {OUTPUT_FILE}")
    print(f"   [OK] Records: {len(df_output):,}")
    print(f"   [OK] File size: {df_output.memory_usage(deep=True).sum() / 1024 / 1024:.1f} MB")
    
    # Summary
    print(f"\n" + "=" * 70)
    print(f"FILTERING COMPLETE")
    print(f"=" * 70)
    print(f"Delivered dataset: {len(df_filtered):,} videos in French, German, Dutch")
    print(f"Ready for Sales Director handoff")
    print(f"=" * 70 + "\n")
    
    return df_filtered


# ============================================================================
# VALIDATION & EXAMPLES
# ============================================================================

def show_sample_records(df_filtered, n=5):
    """
    Show sample filtered records for validation
    """
    print(f"Sample {n} records from filtered dataset:\n")
    
    for idx, row in df_filtered.head(n).iterrows():
        print(f"Record {idx+1}:")
        print(f"  Language: {row['detected_language'].upper()}")
        print(f"  Confidence: {row['language_confidence']:.3f}")
        print(f"  Source: {row['detection_source']}")
        print(f"  Title: {row['title'][:80]}")
        print(f"  Views: {row['views']:,}")
        print()


# ============================================================================
# EXECUTION
# ============================================================================

if __name__ == "__main__":
    # Run filtering
    df_filtered = filter_youtube_by_language()
    
    # Show samples for validation
    print("\nSAMPLE RECORDS FROM FILTERED DATASET:")
    print("=" * 70)
    show_sample_records(df_filtered, n=3)
    
    print("✓ Dataset ready for Sales Director")
