"""
report_export.py
------------------
Builds a downloadable Markdown report combining the Python-computed analysis
and (optionally) the LLM-generated narrative insights. No LLM calls here.
"""

from datetime import datetime


def build_markdown_report(analysis_summary: dict, insights: dict | None, filename: str):
    lines = []
    lines.append(f"# Business Intelligence Report")
    lines.append(f"**Source file:** {filename}  ")
    lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("")
    lines.append("## Dataset Overview")
    lines.append(f"- Rows: {analysis_summary['row_count']}")
    lines.append(f"- Columns: {analysis_summary['column_count']}")
    cr = analysis_summary["cleaning_report"]
    lines.append(f"- Duplicates removed: {cr.get('duplicates_removed', 0)}")
    lines.append(f"- Columns converted to numeric: {', '.join(cr.get('columns_converted_to_numeric', [])) or 'none'}")
    lines.append(f"- Columns converted to datetime: {', '.join(cr.get('columns_converted_to_datetime', [])) or 'none'}")
    lines.append("")

    lines.append("## KPIs")
    for col, stats in analysis_summary["kpis"].items():
        lines.append(f"### {col}")
        lines.append(f"- Sum: {stats['sum']}")
        lines.append(f"- Mean: {stats['mean']}")
        lines.append(f"- Median: {stats['median']}")
        lines.append(f"- Std Dev: {stats['std']}")
        lines.append(f"- Min / Max: {stats['min']} / {stats['max']}")
        lines.append("")

    if analysis_summary["outliers"]:
        lines.append("## Anomalies / Outliers (IQR method)")
        for col, o in analysis_summary["outliers"].items():
            lines.append(f"- **{col}**: {o['count']} outliers ({o['pct']}%), expected range [{o['lower_bound']}, {o['upper_bound']}]")
        lines.append("")

    if analysis_summary["trends"]:
        lines.append("## Trends")
        for col, t in analysis_summary["trends"].items():
            lines.append(f"- **{col}**: {t['direction']} (R² = {t['r_squared']}, based on {t['date_column_used']})")
        lines.append("")

    if analysis_summary["correlations"]:
        lines.append("## Correlations")
        for c in analysis_summary["correlations"]:
            lines.append(f"- {c['column_a']} vs {c['column_b']}: {c['correlation']} ({c['strength']}, {c['direction']})")
        lines.append("")

    if insights:
        lines.append("## AI-Generated Business Insights")
        lines.append(f"**Summary:** {insights.get('headline_summary', '')}")
        lines.append("")
        if insights.get("key_insights"):
            lines.append("**Key Insights:**")
            for i in insights["key_insights"]:
                lines.append(f"- {i}")
            lines.append("")
        if insights.get("risks_or_anomalies"):
            lines.append("**Risks / Anomalies:**")
            for i in insights["risks_or_anomalies"]:
                lines.append(f"- {i}")
            lines.append("")
        if insights.get("recommendations"):
            lines.append("**Recommendations:**")
            for i in insights["recommendations"]:
                lines.append(f"- {i}")
            lines.append("")

    return "\n".join(lines)
