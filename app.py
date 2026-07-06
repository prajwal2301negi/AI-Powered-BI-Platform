"""
app.py
-------
AI-Powered Business Intelligence Platform (beginner-friendly build)

- Upload CSV / Excel
- Clean automatically (pandas)
- Compute KPIs, outliers, trends, correlations (pandas/numpy/scipy)
- Show interactive dashboard (Plotly)
- ONE optional Groq LLM call at the end, sending only a small JSON summary
- Export a Markdown report

Run with:  streamlit run app.py
"""

from dotenv import load_dotenv
import streamlit as st
import pandas as pd

load_dotenv()  

from modules.data_cleaning import load_file, clean_dataframe

from modules.data_cleaning import load_file, clean_dataframe
from modules.analysis import build_analysis_summary
from modules.visualizations import (
    kpi_cards, trend_chart, distribution_chart, category_bar_chart,
    correlation_heatmap, outlier_scatter, scatter_relationship,
)
from modules.llm_insights import generate_business_insights
from modules.report_export import build_markdown_report

st.set_page_config(
    page_title="BI Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# Styling (Notion / Linear / Stripe inspired: clean, light, generous spacing)
# ---------------------------------------------------------------------------
st.markdown("""
<style>
    .main { background-color: #FAFAFA; }
    .block-container { padding-top: 2rem; max-width: 1200px; }
    h1, h2, h3 { font-family: 'Inter', sans-serif; color: #111827; }
    .kpi-card {
        background: white; border: 1px solid #E5E7EB; border-radius: 12px;
        padding: 1.2rem 1.4rem; box-shadow: 0 1px 2px rgba(0,0,0,0.04);
    }
    .kpi-title { color: #6B7280; font-size: 0.85rem; font-weight: 500; text-transform: uppercase; letter-spacing: 0.03em; }
    .kpi-value { color: #111827; font-size: 1.8rem; font-weight: 700; margin-top: 0.2rem; }
    .kpi-subtitle { color: #9CA3AF; font-size: 0.8rem; margin-top: 0.2rem; }
    .section-divider { border-top: 1px solid #E5E7EB; margin: 1.8rem 0; }
    .stButton>button {
        background-color: #4F46E5; color: white; border-radius: 8px; border: none;
        padding: 0.5rem 1.2rem; font-weight: 600;
    }
    .stButton>button:hover { background-color: #4338CA; }

    /* Force readable text in info/success/warning/error boxes no matter the theme */
    div[data-testid="stAlert"] p,
    div[data-testid="stAlertContentInfo"] p,
    div[data-testid="stAlertContentSuccess"] p,
    div[data-testid="stAlertContentWarning"] p,
    div[data-testid="stAlertContentError"] p {
        color: #111827 !important;
    }
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 📊 BI Platform")
    st.caption("Upload data → auto-clean → analyze → dashboard → optional AI insights")
    st.markdown("---")
    uploaded_file = st.file_uploader("Upload CSV or Excel", type=["csv", "xlsx", "xls"])

groq_key_input = None  # Groq key is read from the GROQ_API_KEY environment variable / .env file

st.title("AI-Powered Business Intelligence Platform")
st.caption("All cleaning, statistics, KPIs, outlier detection, trends, and correlations are computed with Python (pandas/numpy/scipy) — never by an LLM. The LLM is only called once you click **Generate AI Insights**, and it only ever receives a small JSON summary.")

if uploaded_file is None:
    st.info("👈 Upload a CSV or Excel file from the sidebar to get started.")
    st.stop()

# ---------------------------------------------------------------------------
# 1. Load + clean
# ---------------------------------------------------------------------------
with st.spinner("Loading and cleaning data..."):
    raw_df = load_file(uploaded_file)
    df, cleaning_report = clean_dataframe(raw_df)

st.success(f"Loaded **{cleaning_report['original_rows']}** rows → cleaned to **{cleaning_report['final_rows']}** rows, **{cleaning_report['final_columns']}** columns.")

with st.expander("🧹 View cleaning report"):
    st.json(cleaning_report)

with st.expander("👀 Preview cleaned data (first 20 rows)"):
    st.dataframe(df.head(20), use_container_width=True)

# ---------------------------------------------------------------------------
# 2. Analysis (pure Python)
# ---------------------------------------------------------------------------
analysis_summary, numeric_cols, datetime_cols, categorical_cols = build_analysis_summary(df, cleaning_report)

st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
st.header("Key Performance Indicators")

if analysis_summary["kpis"]:
    cards = kpi_cards(analysis_summary["kpis"])
    cols = st.columns(len(cards)) if cards else []
    for c, card in zip(cols, cards):
        with c:
            st.markdown(f"""
            <div class="kpi-card">
                <div class="kpi-title">{card['title']}</div>
                <div class="kpi-value">{card['value']:,}</div>
                <div class="kpi-subtitle">{card['subtitle']}</div>
            </div>
            """, unsafe_allow_html=True)
else:
    st.info("No numeric columns found to compute KPIs.")

# ---------------------------------------------------------------------------
# 3. Dashboard: trends, distributions, categories, correlations, anomalies
# ---------------------------------------------------------------------------
st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
st.header("Trends")

if datetime_cols and numeric_cols:
    date_col = datetime_cols[0]
    trend_metric = st.selectbox("Metric to plot over time", numeric_cols, key="trend_metric")
    st.plotly_chart(trend_chart(df, date_col, trend_metric), use_container_width=True)
    trend_info = analysis_summary["trends"].get(trend_metric)
    if trend_info:
        st.caption(f"Trend detected: **{trend_info['direction']}** (R² = {trend_info['r_squared']}, p = {trend_info['p_value']})")
else:
    st.info("No datetime column detected, so time-based trend charts are unavailable. Numeric distributions are shown below instead.")

st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
st.header("Distributions")

if numeric_cols:
    dist_col = st.selectbox("Column", numeric_cols, key="dist_col")
    st.plotly_chart(distribution_chart(df, dist_col), use_container_width=True)
else:
    st.info("No numeric columns available.")

if categorical_cols:
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    st.header("Category Breakdown")
    cat_col = st.selectbox("Category column", categorical_cols, key="cat_col")
    st.plotly_chart(category_bar_chart(df, cat_col), use_container_width=True)

if len(numeric_cols) >= 2:
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    st.header("Correlations")
    st.plotly_chart(correlation_heatmap(df, numeric_cols), use_container_width=True)
    if analysis_summary["correlations"]:
        top_pair = analysis_summary["correlations"][0]
        st.plotly_chart(
            scatter_relationship(df, top_pair["column_a"], top_pair["column_b"]),
            use_container_width=True,
        )
        st.caption(f"Strongest relationship: **{top_pair['column_a']}** vs **{top_pair['column_b']}** ({top_pair['strength']}, {top_pair['direction']}, r = {top_pair['correlation']})")
    else:
        st.caption("No strong correlations (|r| ≥ 0.6) detected between numeric columns.")

if analysis_summary["outliers"]:
    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
    st.header("Anomalies")
    outlier_col = st.selectbox("Column", list(analysis_summary["outliers"].keys()), key="outlier_col")
    o = analysis_summary["outliers"][outlier_col]
    st.plotly_chart(outlier_scatter(df, outlier_col, o["lower_bound"], o["upper_bound"]), use_container_width=True)
    st.caption(f"**{o['count']}** anomalies detected ({o['pct']}% of values), outside range [{o['lower_bound']}, {o['upper_bound']}]")

# ---------------------------------------------------------------------------
# 4. AI Insights (Groq) - called ONCE, only on button click, only small JSON
# ---------------------------------------------------------------------------
st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
st.header("AI-Generated Business Insights")
st.caption("Click below to send the computed summary (KPIs, outliers, trends, correlations only — never raw rows) to the LLM for a narrative write-up.")

if "insights" not in st.session_state:
    st.session_state.insights = None

if st.button("✨ Generate AI Insights"):
    with st.spinner("Calling Groq (single request, JSON summary only)..."):
        try:
            st.session_state.insights = generate_business_insights(analysis_summary, api_key=groq_key_input or None)
        except Exception as e:
            st.error(str(e))

if st.session_state.insights:
    ins = st.session_state.insights
    st.subheader("Executive Summary")
    st.write(ins.get("headline_summary", ""))

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Key Insights")
        for item in ins.get("key_insights", []):
            st.markdown(f"- {item}")
        st.subheader("Recommendations")
        for item in ins.get("recommendations", []):
            st.markdown(f"- {item}")
    with col2:
        st.subheader("Risks / Anomalies")
        for item in ins.get("risks_or_anomalies", []):
            st.markdown(f"- {item}")

# ---------------------------------------------------------------------------
# 5. Export report
# ---------------------------------------------------------------------------
st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)
st.header("Export Report")

report_md = build_markdown_report(analysis_summary, st.session_state.insights, uploaded_file.name)
st.download_button(
    "⬇️ Download Markdown Report",
    data=report_md,
    file_name="business_intelligence_report.md",
    mime="text/markdown",
)