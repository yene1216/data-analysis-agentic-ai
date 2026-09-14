"""Comprehensive dataset profiling engine."""
import pandas as pd
import numpy as np
from typing import Any, Optional
import json


def _safe_val(v: Any) -> Any:
    """Convert numpy/pandas types to JSON-serializable Python types."""
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return None if np.isnan(v) else float(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    if isinstance(v, (pd.Timestamp,)):
        return v.isoformat()
    if isinstance(v, float) and np.isnan(v):
        return None
    return v


def profile_dataframe(df: pd.DataFrame) -> dict:
    """
    Generate a full profile of a DataFrame.
    Returns a JSON-serializable dict with row/column stats,
    per-column profiles, data quality metrics, and a quality score.
    """
    total_rows = len(df)
    total_cols = len(df.columns)
    total_cells = total_rows * total_cols if total_cols > 0 else 1

    duplicate_rows = int(df.duplicated().sum())
    total_missing = int(df.isnull().sum().sum())
    missing_pct = round(100.0 * total_missing / total_cells, 2) if total_cells else 0.0

    memory_bytes = int(df.memory_usage(deep=True).sum())

    columns_profile = []
    quality_issues = []

    numeric_cols = []
    categorical_cols = []
    date_cols = []
    potential_id_cols = []

    for col in df.columns:
        series = df[col]
        missing_count = int(series.isnull().sum())
        missing_col_pct = round(100.0 * missing_count / total_rows, 2) if total_rows else 0.0
        unique_count = int(series.nunique(dropna=True))
        dtype_str = str(series.dtype)

        col_profile: dict = {
            "name": col,
            "dtype": dtype_str,
            "missing_count": missing_count,
            "missing_pct": missing_col_pct,
            "unique_count": unique_count,
            "cardinality_pct": round(100.0 * unique_count / total_rows, 2) if total_rows else 0.0,
        }

        # Detect type category
        is_numeric = pd.api.types.is_numeric_dtype(series)
        is_datetime = pd.api.types.is_datetime64_any_dtype(series)
        is_bool = pd.api.types.is_bool_dtype(series)

        # Try to detect hidden dates in string columns
        is_potential_date = False
        if not is_datetime and series.dtype == object:
            sample = series.dropna().head(20)
            try:
                parsed = pd.to_datetime(sample, infer_datetime_format=True, errors="coerce")
                if parsed.notna().sum() / max(len(sample), 1) > 0.8:
                    is_potential_date = True
            except Exception:
                pass

        col_profile["is_numeric"] = is_numeric
        col_profile["is_datetime"] = is_datetime or is_potential_date
        col_profile["is_boolean"] = is_bool
        col_profile["is_potential_id"] = (
            unique_count == total_rows and total_rows > 10
        )

        if is_numeric:
            numeric_cols.append(col)
            non_null = series.dropna()
            if len(non_null):
                col_profile.update({
                    "min": _safe_val(non_null.min()),
                    "max": _safe_val(non_null.max()),
                    "mean": _safe_val(non_null.mean()),
                    "median": _safe_val(non_null.median()),
                    "std": _safe_val(non_null.std()),
                    "q25": _safe_val(non_null.quantile(0.25)),
                    "q75": _safe_val(non_null.quantile(0.75)),
                    "zeros": int((non_null == 0).sum()),
                    "negatives": int((non_null < 0).sum()),
                })
                # Detect outliers via IQR
                q1, q3 = non_null.quantile(0.25), non_null.quantile(0.75)
                iqr = q3 - q1
                outlier_mask = (non_null < q1 - 1.5 * iqr) | (non_null > q3 + 1.5 * iqr)
                col_profile["outlier_count"] = int(outlier_mask.sum())
        elif is_datetime or is_potential_date:
            date_cols.append(col)
        else:
            # Categorical/string
            if unique_count <= 50 or (unique_count / max(total_rows, 1) < 0.05):
                categorical_cols.append(col)
            non_null = series.dropna()
            if len(non_null):
                top_values = non_null.value_counts().head(5).to_dict()
                col_profile["top_values"] = {str(k): int(v) for k, v in top_values.items()}

        if col_profile.get("is_potential_id"):
            potential_id_cols.append(col)

        # Quality issue flags
        if missing_col_pct > 5:
            quality_issues.append({
                "column": col,
                "issue": "high_missing",
                "detail": f"{missing_col_pct:.1f}% missing values",
                "severity": "high" if missing_col_pct > 20 else "medium",
            })
        if unique_count == 1 and total_rows > 1:
            quality_issues.append({
                "column": col,
                "issue": "constant_column",
                "detail": "Column has only one unique value",
                "severity": "low",
            })
        if col_profile.get("outlier_count", 0) > 0:
            outlier_pct = 100.0 * col_profile["outlier_count"] / max(total_rows, 1)
            if outlier_pct > 1:
                quality_issues.append({
                    "column": col,
                    "issue": "outliers",
                    "detail": f"{col_profile['outlier_count']} potential outliers ({outlier_pct:.1f}%)",
                    "severity": "medium",
                })

        columns_profile.append(col_profile)

    # Quality score (0-100)
    score = 100
    score -= min(30, missing_pct * 3)  # up to -30 for missing
    dup_pct = 100.0 * duplicate_rows / max(total_rows, 1)
    score -= min(20, dup_pct * 5)  # up to -20 for duplicates
    score -= min(10, len(quality_issues) * 2)  # up to -10 for other issues
    quality_score = max(0, round(score, 1))

    if duplicate_rows > 0:
        quality_issues.insert(0, {
            "column": None,
            "issue": "duplicate_rows",
            "detail": f"{duplicate_rows} duplicate rows ({dup_pct:.1f}%)",
            "severity": "medium",
        })

    return {
        "summary": {
            "row_count": total_rows,
            "column_count": total_cols,
            "duplicate_rows": duplicate_rows,
            "total_missing": total_missing,
            "missing_pct": missing_pct,
            "memory_bytes": memory_bytes,
            "memory_human": _human_bytes(memory_bytes),
        },
        "column_types": {
            "numeric": numeric_cols,
            "categorical": categorical_cols,
            "datetime": date_cols,
            "potential_ids": potential_id_cols,
        },
        "columns": columns_profile,
        "quality": {
            "score": quality_score,
            "issues": quality_issues,
        },
    }


def _human_bytes(b: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if b < 1024:
            return f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} TB"
