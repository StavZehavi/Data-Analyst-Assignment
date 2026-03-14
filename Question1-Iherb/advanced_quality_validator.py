"""
iHerb Products - Advanced Quality Scorer
Computes per-record quality scores and exports iherb_quality_scores.csv + quality_report.json.
Called before iherb_data_quality_analysis.py in run_all_questions.bat.
"""

import pandas as pd
import numpy as np
import json
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

from pathlib import Path
_HERE    = Path(__file__).parent
FILE     = _HERE.parent / 'datasets' / 'iherb products.csv'
OUT_CSV  = _HERE / 'iherb_quality_scores.csv'
OUT_JSON = _HERE / 'quality_report.json'

df = pd.read_csv(FILE)

# ── Per-record quality score (0-100) ──────────────────────────────────────────
critical = ['item_id', 'title', 'price', 'url', 'availability']
critical_score = sum((~df[f].isnull()).astype(int) * 20 for f in critical)

prices      = pd.to_numeric(df['price'].fillna('').str.replace('$', '').str.replace(',', ''), errors='coerce')
price_valid = ((prices > 0) & (prices < 100_000)).astype(int) * 10
avail_valid = df['availability'].isin(['in_stock', 'out_of_stock', 'unknown', 'preorder']).astype(int) * 10

df['quality_score'] = ((critical_score + price_valid + avail_valid) / 1.2).round(2)

# ── Anomaly counts (for JSON report) ──────────────────────────────────────────
dup_items    = int(df[df['item_id'].duplicated(keep=False)]['item_id'].nunique())
dup_urls     = int(df[df['url'].duplicated(keep=False)]['url'].nunique())
ts           = pd.to_datetime(df['timestamp'], errors='coerce')
future_ts    = int((df.index[ts > datetime.now()]).shape[0])
missing_crit = int((df['item_id'].isnull() | df['title'].isnull() | df['price'].isnull()).sum())

sale  = pd.to_numeric(df['sale_price'].fillna('').str.replace('$', '').str.replace(',', ''), errors='coerce')
logic_err = int(((sale > prices) & prices.notna() & sale.notna()).sum())

report = {
    'dataset': 'iHerb Products',
    'report_date': datetime.now().isoformat(),
    'total_records': len(df),
    'quality_score_mean': float(df['quality_score'].mean()),
    'score_distribution': {
        'excellent_90_100': int(((df['quality_score'] >= 90)).sum()),
        'good_80_89':       int(((df['quality_score'] >= 80) & (df['quality_score'] < 90)).sum()),
        'fair_70_79':       int(((df['quality_score'] >= 70) & (df['quality_score'] < 80)).sum()),
        'poor_under_70':    int((df['quality_score'] < 70).sum()),
    },
    'anomalies': {
        'duplicate_item_ids':   dup_items,
        'duplicate_urls':       dup_urls,
        'future_timestamps':    future_ts,
        'missing_critical':     missing_crit,
        'price_logic_errors':   logic_err,
    }
}

# ── Export ─────────────────────────────────────────────────────────────────────
df[['item_id', 'title', 'price', 'url', 'availability', 'quality_score']].to_csv(OUT_CSV, index=False)

def _safe(v):
    if isinstance(v, dict):   return {_safe(k): _safe(x) for k, x in v.items()}
    if isinstance(v, list):   return [_safe(x) for x in v]
    if isinstance(v, (np.integer,)):  return int(v)
    if isinstance(v, (np.floating,)): return None if np.isnan(v) else float(v)
    return v

with open(OUT_JSON, 'w', encoding='utf-8') as f:
    json.dump(_safe(report), f, indent=2)

print(f"[Q1 validator] Quality scores exported: {len(df):,} records -> iherb_quality_scores.csv | quality_report.json")
