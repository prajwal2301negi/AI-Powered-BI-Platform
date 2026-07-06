"""
analysis.py
------------
All statistics, KPI calculation, outlier/anomaly detection, trend detection,
and correlation analysis. 100% Python/pandas/numpy/scipy. No LLM calls.
"""

import numpy as np
import pandas as pd
from scipy import stats


def get_column_types(df: pd.DataFrame):
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    datetime_cols = df.select_dtypes(include=["datetime64[ns]"]).columns.tolist()
    categorical_cols = [c for c in df.columns if c not in numeric_cols and c not in datetime_cols]
    return numeric_cols, datetime_cols, categorical_cols


def compute_kpis(df: pd.DataFrame, numeric_cols):
    """Basic KPI summary for every numeric column."""
    kpis = {}
    for col in numeric_cols:
        series = df[col].dropna()
        if series.empty:
            continue
        kpis[col] = {
            "sum": round(float(series.sum()), 2),
            "mean": round(float(series.mean()), 2),
            "median": round(float(series.median()), 2),
            "std": round(float(series.std()), 2) if len(series) > 1 else 0.0,
            "min": round(float(series.min()), 2),
            "max": round(float(series.max()), 2),
            "count": int(series.count()),
        }
    return kpis


def detect_outliers(df: pd.DataFrame, numeric_cols):
    """
    IQR-based outlier detection for each numeric column.
    Returns a dict: column -> {count, pct, sample_indices}
    """
    outlier_report = {}
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) < 5:
            continue
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        mask = (series < lower) | (series > upper)
        count = int(mask.sum())
        if count > 0:
            outlier_report[col] = {
                "count": count,
                "pct": round(count / len(series) * 100, 2),
                "lower_bound": round(float(lower), 2),
                "upper_bound": round(float(upper), 2),
            }
    return outlier_report


def detect_trends(df: pd.DataFrame, datetime_cols, numeric_cols):
    """
    For each datetime column + numeric column pair, fit a simple linear
    regression (via scipy.stats.linregress) against time to detect trend
    direction and strength.
    """
    trends = {}
    if not datetime_cols:
        return trends

    date_col = datetime_cols[0]  # use first datetime column found
    temp = df[[date_col] + numeric_cols].dropna(subset=[date_col]).sort_values(date_col)
    if temp.empty:
        return trends

    x = (temp[date_col] - temp[date_col].min()).dt.days.values.astype(float)

    for col in numeric_cols:
        y = temp[col].values.astype(float)
        valid = ~np.isnan(y)
        if valid.sum() < 3 or np.all(x[valid] == x[valid][0]):
            continue
        slope, intercept, r_value, p_value, std_err = stats.linregress(x[valid], y[valid])
        if p_value < 0.05 and abs(r_value) > 0.2:
            direction = "increasing" if slope > 0 else "decreasing"
        else:
            direction = "no significant trend"
        trends[col] = {
            "direction": direction,
            "slope": round(float(slope), 4),
            "r_squared": round(float(r_value ** 2), 3),
            "p_value": round(float(p_value), 4),
            "date_column_used": date_col,
        }
    return trends


def compute_correlations(df: pd.DataFrame, numeric_cols, threshold=0.6):
    """Return pairs of numeric columns with correlation above threshold."""
    if len(numeric_cols) < 2:
        return []
    corr_matrix = df[numeric_cols].corr(numeric_only=True)
    pairs = []
    seen = set()
    for col_a in numeric_cols:
        for col_b in numeric_cols:
            if col_a == col_b:
                continue
            key = tuple(sorted([col_a, col_b]))
            if key in seen:
                continue
            seen.add(key)
            value = corr_matrix.loc[col_a, col_b]
            if pd.notna(value) and abs(value) >= threshold:
                pairs.append({
                    "column_a": col_a,
                    "column_b": col_b,
                    "correlation": round(float(value), 3),
                    "strength": "strong" if abs(value) >= 0.8 else "moderate",
                    "direction": "positive" if value > 0 else "negative",
                })
    pairs.sort(key=lambda p: abs(p["correlation"]), reverse=True)
    return pairs


def top_categories(df: pd.DataFrame, categorical_cols, top_n=5):
    """Most frequent values for each categorical column (for dashboard + summary)."""
    result = {}
    for col in categorical_cols:
        counts = df[col].value_counts(dropna=True).head(top_n)
        if not counts.empty:
            result[col] = {str(k): int(v) for k, v in counts.items()}
    return result


def build_analysis_summary(df, cleaning_report):
    """
    Runs the full analysis pipeline and returns a compact dict summary
    suitable for both the dashboard AND for sending (as small JSON) to the LLM.
    """
    numeric_cols, datetime_cols, categorical_cols = get_column_types(df)

    summary = {
        "row_count": len(df),
        "column_count": len(df.columns),
        "columns": {
            "numeric": numeric_cols,
            "datetime": datetime_cols,
            "categorical": categorical_cols,
        },
        "cleaning_report": cleaning_report,
        "kpis": compute_kpis(df, numeric_cols),
        "outliers": detect_outliers(df, numeric_cols),
        "trends": detect_trends(df, datetime_cols, numeric_cols),
        "correlations": compute_correlations(df, numeric_cols),
        "top_categories": top_categories(df, categorical_cols),
    }
    return summary, numeric_cols, datetime_cols, categorical_cols
