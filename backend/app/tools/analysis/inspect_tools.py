"""Dataset inspection and profiling tools."""
from __future__ import annotations
import pandas as pd
import numpy as np
from app.agent.tool_registry import Tool
from app.data.profilers.profiler import profile_dataframe

# Global in-memory dataset store (keyed by dataset_id → DataFrame)
# In production this would be backed by a file system / object store cache
_dataset_store: dict[str, pd.DataFrame] = {}


def register_dataset(dataset_id: str, df: pd.DataFrame) -> None:
    _dataset_store[dataset_id] = df


def get_dataset(dataset_id: str) -> pd.DataFrame | None:
    return _dataset_store.get(dataset_id)


def _safe(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return None if np.isnan(v) else float(v)
    if isinstance(v, float) and np.isnan(v):
        return None
    return v


class InspectDatasetTool(Tool):
    name = "inspect_dataset"
    description = "Get basic information about a dataset: shape, column names, data types, and a small sample."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string", "description": "The dataset ID to inspect"},
            "sample_rows": {"type": "integer", "description": "Number of sample rows to return (default 10)", "default": 10},
        },
        "required": ["dataset_id"],
    }

    async def execute(self, dataset_id: str, sample_rows: int = 10) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found in memory"}

        sample = df.head(sample_rows).fillna("").astype(str).to_dict(orient="records")
        return {
            "dataset_id": dataset_id,
            "row_count": len(df),
            "column_count": len(df.columns),
            "columns": [
                {"name": col, "dtype": str(df[col].dtype)}
                for col in df.columns
            ],
            "sample": sample,
        }


class ProfileDatasetTool(Tool):
    name = "profile_dataset"
    description = "Run a full data quality profile on a dataset: missing values, duplicates, statistics, outliers, and quality score."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string", "description": "The dataset ID to profile"},
        },
        "required": ["dataset_id"],
    }

    async def execute(self, dataset_id: str) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}
        return profile_dataframe(df)


class GetSchemaTool(Tool):
    name = "get_schema"
    description = "Get the detailed column schema of a dataset including types and sample values."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
        },
        "required": ["dataset_id"],
    }

    async def execute(self, dataset_id: str) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}
        columns = []
        for col in df.columns:
            non_null = df[col].dropna()
            sample = non_null.head(3).tolist()
            sample = [str(v) for v in sample]
            columns.append({
                "name": col,
                "dtype": str(df[col].dtype),
                "nullable": bool(df[col].isnull().any()),
                "unique_count": int(df[col].nunique()),
                "sample_values": sample,
            })
        return {"dataset_id": dataset_id, "columns": columns, "row_count": len(df)}


class GetColumnStatsTool(Tool):
    name = "get_column_statistics"
    description = "Get detailed statistics for one or more columns: min, max, mean, median, std, quantiles."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "columns": {"type": "array", "items": {"type": "string"}, "description": "Column names to analyze"},
        },
        "required": ["dataset_id", "columns"],
    }

    async def execute(self, dataset_id: str, columns: list[str]) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        result = {}
        for col in columns:
            if col not in df.columns:
                result[col] = {"error": f"Column '{col}' not found. Available: {list(df.columns)}"}
                continue
            s = df[col].dropna()
            if pd.api.types.is_numeric_dtype(s):
                result[col] = {
                    "count": int(s.count()),
                    "min": _safe(s.min()),
                    "max": _safe(s.max()),
                    "mean": _safe(s.mean()),
                    "median": _safe(s.median()),
                    "std": _safe(s.std()),
                    "q25": _safe(s.quantile(0.25)),
                    "q75": _safe(s.quantile(0.75)),
                    "missing": int(df[col].isnull().sum()),
                }
            else:
                vc = s.value_counts().head(10).to_dict()
                result[col] = {
                    "count": int(s.count()),
                    "unique": int(s.nunique()),
                    "top_values": {str(k): int(v) for k, v in vc.items()},
                    "missing": int(df[col].isnull().sum()),
                }
        return {"dataset_id": dataset_id, "statistics": result}


class CountRowsTool(Tool):
    name = "count_rows"
    description = "Count rows in a dataset, optionally with a filter condition."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "filter_column": {"type": "string", "description": "Optional column to filter on"},
            "filter_value": {"description": "Optional value to filter for"},
        },
        "required": ["dataset_id"],
    }

    async def execute(self, dataset_id: str, filter_column: str | None = None, filter_value=None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}
        if filter_column and filter_value is not None:
            if filter_column not in df.columns:
                return {"error": f"Column '{filter_column}' not found"}
            count = int((df[filter_column] == filter_value).sum())
            return {"total_rows": len(df), "filtered_rows": count, "filter": f"{filter_column} = {filter_value}"}
        return {"total_rows": len(df)}
