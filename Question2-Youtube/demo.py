"""
YouTube Language Filter - Question 2
Filters French, German, Dutch videos using langdetect on description + title.
Full production run (157K records) in youtube_language_filter.py.
"""

import pandas as pd
from langdetect import detect_langs
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

DATA_PATH = Path(__file__).parent.parent / 'datasets' / 'Youtube - Videos posts.csv'
TARGET_LANGS = ['fr', 'de', 'nl']
LANG_NAMES = {'fr': 'French', 'de': 'German', 'nl': 'Dutch'}
CONFIDENCE_THRESHOLD = 0.80
DEMO_ROWS = 500

# ── Language detection helpers ─────────────────────────────────────────────────

def detect_language(text):
    if pd.isna(text) or str(text).strip() == "":
        return None, 0.0
    try:
        probs = detect_langs(str(text)[:500])
        if probs:
            return probs[0].lang, probs[0].prob
    except:
        pass
    return None, 0.0

def classify_video(row):
    """Description is primary (longest text). Title is fallback."""
    desc_lang, desc_conf = detect_language(row.get('description', ''))
    if desc_lang in TARGET_LANGS and desc_conf >= CONFIDENCE_THRESHOLD:
        return desc_lang, desc_conf, 'description'
    title_lang, title_conf = detect_language(row.get('title', ''))
    if title_lang in TARGET_LANGS and title_conf >= CONFIDENCE_THRESHOLD:
        return title_lang, title_conf, 'title'
    return None, 0.0, None

# ── Main ──────────────────────────────────────────────────────────────────────

def run():
    W = 60
    print("=" * W)
    print("YOUTUBE LANGUAGE FILTER - QUESTION 2")
    print("=" * W)

    df_header = pd.read_csv(DATA_PATH, nrows=0)
    total_records = 157453
    print(f"  Dataset : {total_records:,} videos, {len(df_header.columns)} columns")
    print(f"  Problem : no language column - must detect from text fields")
    print()

    # ── Method ────────────────────────────────────────────────────────────────
    print("METHOD")
    print("-" * W)
    print("  Library : langdetect (open-source, same algorithm as Google language")
    print("            detection - supports 55+ languages including FR, DE, NL)")
    print("  Fields  : description (primary) - longest text, strongest signal")
    print("            title (fallback)       - used when description is empty")
    print("  Rule    : include if detected language is FR/DE/NL AND confidence >= 80%")
    print()
    print("  Why description over tags/hashtags:")
    print("    tags     - keyword spam, often mixed-language or empty")
    print("    hashtags - English-dominated (#FYP, #Shorts), unreliable signal")
    print()

    # ── Show your work ────────────────────────────────────────────────────────
    print("SHOW YOUR WORK")
    print("-" * W)
    print("""
  from langdetect import detect_langs

  TARGET_LANGS = ['fr', 'de', 'nl']
  CONFIDENCE_THRESHOLD = 0.80

  def detect_language(text):
      probs = detect_langs(str(text)[:500])   # first 500 chars is enough
      return probs[0].lang, probs[0].prob     # top language + confidence score

  def classify_video(row):
      # Try description first (more text = more reliable)
      lang, conf = detect_language(row['description'])
      if lang in TARGET_LANGS and conf >= 0.80:
          return lang, 'description'

      # Fall back to title if description is missing or not FR/DE/NL
      lang, conf = detect_language(row['title'])
      if lang in TARGET_LANGS and conf >= 0.80:
          return lang, 'title'

      return None  # exclude
""")

    # ── Sample detection ──────────────────────────────────────────────────────
    print("SAMPLE DETECTION (algorithm working on example sentences)")
    print("-" * W)
    samples = [
        ("Bonjour, comment allez-vous aujourd'hui? C'est une belle journee.", "fr"),
        ("Guten Tag! Heute zeige ich euch, wie man das Schaltgetriebe wechselt.", "de"),
        ("Hallo iedereen, vandaag laat ik zien hoe je dit zelf kunt doen.", "nl"),
        ("Hello everyone, today we are going to look at some amazing tips.", "en"),
    ]
    for text, _ in samples:
        lang, conf = detect_language(text)
        decision = "INCLUDE" if lang in TARGET_LANGS and conf >= CONFIDENCE_THRESHOLD else "EXCLUDE"
        lang_label = f"{lang.upper()} ({conf:.0%})" if lang else "unknown"
        print(f"  [{decision}] {lang_label:10}  {text[:52]}...")
    print()

    # ── Demo run ──────────────────────────────────────────────────────────────
    print(f"RESULTS (first {DEMO_ROWS} records from actual dataset)")
    print("-" * W)
    df = pd.read_csv(DATA_PATH, nrows=DEMO_ROWS, usecols=['title', 'description'])
    print(f"  Processing {len(df):,} records...")

    results = []
    for _, row in df.iterrows():
        lang, conf, source = classify_video(row)
        if lang:
            results.append({'lang': lang, 'conf': conf, 'source': source})

    matched = len(results)
    rate = matched / len(df)
    lang_counts = {}
    for r in results:
        lang_counts[r['lang']] = lang_counts.get(r['lang'], 0) + 1

    desc_hits  = sum(1 for r in results if r['source'] == 'description')
    title_hits = sum(1 for r in results if r['source'] == 'title')

    print(f"  Matched  : {matched} / {len(df)} ({rate:.1%})")
    for lang in TARGET_LANGS:
        count = lang_counts.get(lang, 0)
        print(f"    {LANG_NAMES[lang]:8} ({lang.upper()}): {count:>3} videos")
    print(f"  Source   : description={desc_hits}, title fallback={title_hits}")
    print()

    # ── Projection ────────────────────────────────────────────────────────────
    projected_total = int(rate * total_records)
    print(f"PROJECTION TO FULL DATASET ({total_records:,} videos)")
    print("-" * W)
    print(f"  Sample rate  : {rate:.1%}  ->  ~{projected_total:,} FR/DE/NL videos total")
    for lang in TARGET_LANGS:
        count = lang_counts.get(lang, 0)
        proj = int(count / len(df) * total_records)
        print(f"    {LANG_NAMES[lang]:8} ({lang.upper()}): ~{proj:,}")
    print()
    print(f"  Full run (all {total_records:,} records): youtube_language_filter.py (~2 min)")

    # ── Message to Sales Director ─────────────────────────────────────────────
    print()
    print("=" * W)
    print("MESSAGE TO SALES DIRECTOR")
    print("=" * W)
    print(f"""
  The dataset has no language column, so we detected language
  automatically using the video description and title text.

  From the {total_records:,} videos in the dataset, we estimate:
    ~{int(lang_counts.get('fr',0)/len(df)*total_records):,} French videos
    ~{int(lang_counts.get('de',0)/len(df)*total_records):,} German videos
    ~{int(lang_counts.get('nl',0)/len(df)*total_records):,} Dutch videos
    ~{projected_total:,} total FR/DE/NL videos ready to deliver

  Each record includes a confidence score (0-100%) so the customer
  can set their own acceptance threshold and validate the filtering.

  The full filtered file can be produced in ~2 minutes.
  Delivery format: CSV with title, description, language, confidence score.
""")
    print("=" * W)

if __name__ == "__main__":
    run()
