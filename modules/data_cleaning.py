"""
data_cleaning.py
-----------------
All data cleaning is done with pandas/numpy. No LLM calls happen here.

Responsibilities:
- Load CSV / Excel
- Infer & fix column types (numbers stored as text, dates, etc.)
- Handle missing values
- Remove duplicate rows
- Strip whitespace / normalize text columns
- Produce a "cleaning report" describing what was changed
"""

import pandas as pd
import numpy as np


def load_file(uploaded_file):
    """Load a CSV or Excel file into a pandas DataFrame."""
    name = uploaded_file.name.lower()
    if name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    elif name.endswith((".xlsx", ".xls")):
        df = pd.read_excel(uploaded_file)
    else:
        raise ValueError("Unsupported file type. Please upload a .csv or .xlsx file.")
    return df


def _try_numeric(series: pd.Series) -> pd.Series:
    """Try to convert a text column that actually holds numbers (e.g. '$1,200') to float."""
    cleaned = (
        series.astype(str)
        .str.replace(r"[$,€£%]", "", regex=True)
        .str.strip()
    )
    converted = pd.to_numeric(cleaned, errors="coerce")
    # Only accept the conversion if we didn't destroy most of the data
    non_null_original = series.notna().sum()
    non_null_converted = converted.notna().sum()
    if non_null_original > 0 and non_null_converted / non_null_original >= 0.8:
        return converted
    return series


def _try_datetime(series: pd.Series) -> pd.Series:
    """Try to convert a text column to datetime."""
    converted = pd.to_datetime(series, errors="coerce")
    non_null_original = series.notna().sum()
    non_null_converted = converted.notna().sum()
    if non_null_original > 0 and non_null_converted / non_null_original >= 0.8:
        return converted
    return series


def clean_dataframe(df: pd.DataFrame):
    """
    Runs a full cleaning pipeline on the dataframe.
    Returns (cleaned_df, report_dict)
    """
    report = {
        "original_rows": len(df),
        "original_columns": len(df.columns),
        "duplicates_removed": 0,
        "columns_converted_to_numeric": [],
        "columns_converted_to_datetime": [],
        "missing_value_actions": {},
        "text_columns_normalized": [],
    }

    df = df.copy()

    # 1. Normalize column names
    df.columns = [str(c).strip() for c in df.columns]

    # 2. Remove fully empty rows/columns
    df = df.dropna(axis=0, how="all")
    df = df.dropna(axis=1, how="all")

    # 3. Remove duplicate rows
    before = len(df)
    df = df.drop_duplicates()
    report["duplicates_removed"] = before - len(df)

    # 4. Type inference & conversion for object columns
    for col in df.columns:
        if df[col].dtype == object:
            # Strip whitespace on strings
            stripped = df[col].astype(str).str.strip()
            df[col] = stripped.replace({"nan": np.nan, "None": np.nan, "": np.nan})

            numeric_try = _try_numeric(df[col])
            if not numeric_try.equals(df[col]) and pd.api.types.is_numeric_dtype(numeric_try):
                df[col] = numeric_try
                report["columns_converted_to_numeric"].append(col)
                continue

            datetime_try = _try_datetime(df[col])
            if pd.api.types.is_datetime64_any_dtype(datetime_try):
                df[col] = datetime_try
                report["columns_converted_to_datetime"].append(col)
                continue

            report["text_columns_normalized"].append(col)

    # 5. Handle missing values column by column
    for col in df.columns:
        missing_count = df[col].isna().sum()
        if missing_count == 0:
            continue

        missing_pct = missing_count / len(df) if len(df) else 0

        if missing_pct > 0.6:
            # Too much missing -> drop the column
            df = df.drop(columns=[col])
            report["missing_value_actions"][col] = f"dropped column ({missing_pct:.0%} missing)"
            continue

        if pd.api.types.is_numeric_dtype(df[col]):
            median_val = df[col].median()
            df[col] = df[col].fillna(median_val)
            report["missing_value_actions"][col] = f"filled {missing_count} values with median ({median_val:.2f})"
        elif pd.api.types.is_datetime64_any_dtype(df[col]):
            df[col] = df[col].fillna(method="ffill").fillna(method="bfill")
            report["missing_value_actions"][col] = f"filled {missing_count} values via forward/backward fill"
        else:
            mode_val = df[col].mode(dropna=True)
            fill_value = mode_val.iloc[0] if not mode_val.empty else "Unknown"
            df[col] = df[col].fillna(fill_value)
            report["missing_value_actions"][col] = f"filled {missing_count} values with mode ('{fill_value}')"

    report["final_rows"] = len(df)
    report["final_columns"] = len(df.columns)

    return df, report
