"""
llm_insights.py
----------------
The ONLY module in the whole app allowed to call the Groq API.

Rules enforced here:
1. This function is called exactly ONCE per "Generate Insights" click.
2. It never receives the raw dataframe / rows — only the small `analysis_summary`
   JSON dict that was already fully computed by analysis.py / data_cleaning.py.
3. All math, stats, KPIs, outliers, trends, correlations are already done
   before this file is ever touched. The LLM only writes narrative text.
"""

import json
import os
from groq import Groq

MODEL_NAME = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = (
    "You are a senior business intelligence analyst. You will be given a JSON "
    "summary that already contains all statistics, KPIs, outliers, trends, and "
    "correlations for a dataset -- these numbers are final and correct. "
    "Do NOT recompute, contradict, or invent any numbers. "
    "Your only job is to write clear, concise, business-friendly narrative "
    "insights based on the numbers given to you. "
    "Return your answer strictly as JSON with this structure:\n"
    "{\n"
    '  "headline_summary": "1-2 sentence executive summary",\n'
    '  "key_insights": ["insight 1", "insight 2", "insight 3"],\n'
    '  "risks_or_anomalies": ["risk 1", "risk 2"],\n'
    '  "recommendations": ["recommendation 1", "recommendation 2"]\n'
    "}\n"
    "No markdown, no extra text outside the JSON."
)


def _shrink_summary_for_llm(analysis_summary: dict, max_categories=3, max_correlations=5):
    """
    Trim the already-small summary even further before sending it to the LLM,
    to keep token usage to an absolute minimum. Still zero raw rows are ever
    included -- only aggregated numbers.
    """
    trimmed = {
        "row_count": analysis_summary["row_count"],
        "column_count": analysis_summary["column_count"],
        "kpis": analysis_summary["kpis"],
        "outliers": analysis_summary["outliers"],
        "trends": analysis_summary["trends"],
        "correlations": analysis_summary["correlations"][:max_correlations],
        "top_categories": {
            k: v for k, v in list(analysis_summary["top_categories"].items())[:max_categories]
        },
    }
    return trimmed


def generate_business_insights(analysis_summary: dict, api_key: str = None):
    """
    Calls Groq exactly once with a small JSON summary and returns parsed insights.
    Raises a clear error if no API key is configured.
    """
    api_key = api_key or os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "No Groq API key found. Set the GROQ_API_KEY environment variable "
            "or enter it in the sidebar to enable AI insights."
        )

    client = Groq(api_key=api_key)
    payload = _shrink_summary_for_llm(analysis_summary)

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(payload)},
        ],
        temperature=0.3,
        max_tokens=700,
        response_format={"type": "json_object"},
    )

    raw_text = response.choices[0].message.content
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError:
        return {
            "headline_summary": raw_text[:300],
            "key_insights": [],
            "risks_or_anomalies": [],
            "recommendations": [],
        }
