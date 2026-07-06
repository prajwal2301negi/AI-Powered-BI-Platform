# AI-Powered Business Intelligence Platform (Beginner Data Analyst Project)

A Streamlit app that turns a raw CSV/Excel file into a clean, interactive
BI dashboard — with a single optional AI-generated narrative on top.

## What it does

1. **Upload** a `.csv` or `.xlsx` file
2. **Auto-clean** the data (duplicates, missing values, type fixes) — pure pandas
3. **Analyze**: KPIs, IQR-based outlier/anomaly detection, trend detection
   (linear regression via scipy), correlation analysis — pure pandas/numpy/scipy
4. **Dashboard**: interactive Plotly charts (trend lines, distributions,
   category breakdowns, correlation heatmap, anomaly scatter plots)
5. **AI Insights (optional)**: one single call to Groq's LLM, which only ever
   receives a small JSON summary of the numbers already computed — never the
   raw dataset, never asked to do any math
6. **Export**: download a Markdown report combining the analysis and (if
   generated) the AI narrative

## Why the LLM usage is minimal

Per design, the LLM is **only** used to turn already-computed numbers into
readable business language. It is never used for cleaning, statistics, KPI
math, chart selection, outlier detection, trend detection, correlation, or
forecasting — all of that is deterministic Python code in `modules/`. This
keeps the app fast, cheap, reliable, and reproducible; the AI call is a
nice-to-have on top, not a dependency.

See `modules/llm_insights.py` — it is the *only* file in the project that
imports the Groq client, and `generate_business_insights()` is the *only*
function that calls it, exactly once per button click.

## Project structure

```
bi_platform/
├── app.py                     # Streamlit UI (main entry point)
├── requirements.txt
├── sample_sales_data.csv      # sample dataset to try the app with
└── modules/
    ├── data_cleaning.py       # load file, fix types, handle missing/duplicates
    ├── analysis.py            # KPIs, outliers, trends, correlations
    ├── visualizations.py      # rule-based Plotly chart builders
    ├── llm_insights.py        # the ONLY file that calls Groq
    └── report_export.py       # builds the downloadable Markdown report
```

## Setup

1. Create a virtual environment (recommended):
   ```bash
   python3 -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. (Optional, for AI Insights) Get a free Groq API key at
   https://console.groq.com/keys, then either:
   - set it as an environment variable: `export GROQ_API_KEY=your_key_here`
   - or paste it into the sidebar text box when the app is running

4. Run the app:
   ```bash
   streamlit run app.py
   ```

5. Open the URL Streamlit prints (usually `http://localhost:8501`), and
   upload `sample_sales_data.csv` to try it out, or use your own file.

## Notes for learning / extending this project

- All the "data analyst" logic lives in `modules/analysis.py` and
  `modules/data_cleaning.py` — that's the best place to start reading if you
  want to understand or extend the statistics.
- `modules/visualizations.py` shows how chart *type* is chosen with plain
  `if`/rule logic based on column data types, not by asking an LLM.
- If you don't have a Groq API key, everything except the "Generate AI
  Insights" button will still work fully.
