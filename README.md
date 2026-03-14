# Data Analyst Assignment — Bright Data

Four data analysis questions answered using Python and SQL across four real-world datasets.

---

## What's in here

| Folder | Dataset | Question |
|---|---|---|
| `Question1-Iherb/` | iHerb Products (25K records) | Data quality review, validation, gap analysis, dashboard metrics |
| `Question2-Youtube/` | YouTube Videos (157K records) | Filter French, German, Dutch videos using language detection |
| `Question3-Amazon/` | Amazon Products (100K records) | Filter US Electronics, 500+ reviews, sold by Amazon, $50+ |
| `Question4-LinkedIn/` | LinkedIn Profiles (100K records) | Filter US-based Senior+ professionals, gap analysis vs 500K target |

Each question folder contains:
- One or two Python scripts that run the analysis and print results
- A `.sql` file with the equivalent PostgreSQL query

---

## Requirements

- **Python 3.9+** — download from https://www.python.org/downloads/
  - During installation, check **"Add Python to PATH"**
- **pip packages** — three libraries used across all questions:

```
pandas
numpy
langdetect
```

---

## Setup

Open a terminal (Command Prompt or PowerShell) in this folder and run:

```
pip install pandas numpy langdetect
```

That's it. No database required — all SQL queries are run in-memory via SQLite.

---

## Running the scripts

### Run all four questions at once

Double-click `run_all_questions.bat`
or from the terminal:

```
run_all_questions.bat
```

### Run a single question

Each question folder has its own bat file:

```
Question1-Iherb\run_question1.bat
Question2-Youtube\run_question2.bat
Question3-Amazon\run_question3.bat
Question4-LinkedIn\run_question4.bat
```

Double-click any of them, or run from the terminal from within that folder:

```
cd Question1-Iherb
run_question1.bat
```

---

## Datasets

The datasets are not included in this repo due to file size (up to 3 GB per file).
Place the following CSV files in a `datasets/` folder at the project root before running:

| File | Size |
|---|---|
| `iherb products.csv` | ~25K records |
| `Youtube - Videos posts.csv` | ~157K records |
| `Amazon products.csv` | ~500K records |
| `LinkedIn people profiles.csv` | ~100K records |

The scripts reference them automatically — no path changes needed.

---

## Notes

- **Datasets** are in the `datasets/` folder — the scripts reference them automatically, no path changes needed.
- **Question 2** runs on a 500-row sample for speed. The full 157K run is in `youtube_language_filter.py` (~2 min).
- **Question 1** exports `iherb_quality_scores.csv` and `quality_report.json` to the `Question1-Iherb/` folder after running.
