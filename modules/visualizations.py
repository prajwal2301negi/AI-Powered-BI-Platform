"""
visualizations.py
-------------------
Automatic chart selection & generation using Plotly.
Chart type is chosen with simple rule-based Python logic — never by an LLM.
"""

import plotly.express as px
import pandas as pd

TEMPLATE = "plotly_white"
COLOR_SEQUENCE = px.colors.qualitative.Set2


def kpi_cards(kpis: dict):
    """Return a list of (column, metric_label, value) for top-line KPI cards."""
    cards = []
    for col, stats in list(kpis.items())[:4]:
        cards.append({
            "title": col,
            "value": stats["sum"],
            "subtitle": f"avg {stats['mean']} · n={stats['count']}",
        })
    return cards


def trend_chart(df: pd.DataFrame, date_col: str, numeric_col: str):
    temp = df[[date_col, numeric_col]].dropna().sort_values(date_col)
    fig = px.line(
        temp, x=date_col, y=numeric_col,
        title=f"{numeric_col} over time",
        template=TEMPLATE, color_discrete_sequence=COLOR_SEQUENCE,
    )
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10))
    return fig


def distribution_chart(df: pd.DataFrame, numeric_col: str):
    fig = px.histogram(
        df, x=numeric_col, nbins=30,
        title=f"Distribution of {numeric_col}",
        template=TEMPLATE, color_discrete_sequence=COLOR_SEQUENCE,
    )
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10))
    return fig


def category_bar_chart(df: pd.DataFrame, categorical_col: str, top_n=10):
    counts = df[categorical_col].value_counts(dropna=True).head(top_n).reset_index()
    counts.columns = [categorical_col, "count"]
    fig = px.bar(
        counts, x=categorical_col, y="count",
        title=f"Top {categorical_col} values",
        template=TEMPLATE, color_discrete_sequence=COLOR_SEQUENCE,
    )
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10))
    return fig


def correlation_heatmap(df: pd.DataFrame, numeric_cols):
    corr = df[numeric_cols].corr(numeric_only=True)
    fig = px.imshow(
        corr, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
        title="Correlation heatmap", template=TEMPLATE,
    )
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10))
    return fig


def outlier_scatter(df: pd.DataFrame, numeric_col: str, lower, upper):
    temp = df[[numeric_col]].dropna().reset_index()
    temp["status"] = temp[numeric_col].apply(
        lambda v: "Outlier" if (v < lower or v > upper) else "Normal"
    )
    fig = px.scatter(
        temp, x="index", y=numeric_col, color="status",
        title=f"Anomalies in {numeric_col}",
        template=TEMPLATE,
        color_discrete_map={"Outlier": "#EF4444", "Normal": "#94A3B8"},
    )
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10))
    return fig


def scatter_relationship(df: pd.DataFrame, col_a: str, col_b: str):
    fig = px.scatter(
        df, x=col_a, y=col_b, trendline="ols",
        title=f"{col_a} vs {col_b}",
        template=TEMPLATE, color_discrete_sequence=COLOR_SEQUENCE,
    )
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10))
    return fig
