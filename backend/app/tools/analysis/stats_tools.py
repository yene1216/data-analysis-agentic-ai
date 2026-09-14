"""Statistical analysis tools: aggregation, correlation, groupby, growth, etc."""
from __future__ import annotations
import pandas as pd
import numpy as np
from app.agent.tool_registry import Tool
from app.tools.analysis.inspect_tools import get_dataset


def _safe(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return None if np.isnan(v) else float(v)
    if isinstance(v, float) and (np.isnan(v) or np.isinf(v)):
        return None
    return v


class AggregateDataTool(Tool):
    name = "aggregate_data"
    description = "Aggregate data: sum, mean, count, min, max, median on numeric columns, optionally grouped by one or more columns."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "value_column": {"type": "string", "description": "Numeric column to aggregate"},
            "agg_function": {
                "type": "string",
                "enum": ["sum", "mean", "count", "min", "max", "median", "std"],
                "description": "Aggregation function to apply",
            },
            "group_by": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Optional columns to group by",
            },
            "top_n": {"type": "integer", "description": "Return only top N rows (by result, descending)", "default": 0},
        },
        "required": ["dataset_id", "value_column", "agg_function"],
    }

    async def execute(
        self,
        dataset_id: str,
        value_column: str,
        agg_function: str,
        group_by: list[str] | None = None,
        top_n: int = 0,
    ) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}
        if value_column not in df.columns:
            return {"error": f"Column '{value_column}' not found. Available: {list(df.columns)}"}

        agg_map = {
            "sum": "sum", "mean": "mean", "count": "count",
            "min": "min", "max": "max", "median": "median", "std": "std",
        }
        if agg_function not in agg_map:
            return {"error": f"Unknown function '{agg_function}'"}

        if group_by:
            missing = [c for c in group_by if c not in df.columns]
            if missing:
                return {"error": f"Group-by columns not found: {missing}"}
            result_df = df.groupby(group_by)[value_column].agg(agg_map[agg_function]).reset_index()
            result_df.columns = list(group_by) + [f"{agg_function}_{value_column}"]
            result_df = result_df.sort_values(f"{agg_function}_{value_column}", ascending=False)
            if top_n and top_n > 0:
                result_df = result_df.head(top_n)
            records = []
            for row in result_df.to_dict(orient="records"):
                records.append({k: _safe(v) if isinstance(v, (np.integer, np.floating, float)) else str(v) for k, v in row.items()})
            return {
                "group_by": group_by,
                "value_column": value_column,
                "agg_function": agg_function,
                "rows": len(records),
                "data": records,
            }
        else:
            series = df[value_column].dropna()
            val = getattr(series, agg_map[agg_function])()
            return {
                "value_column": value_column,
                "agg_function": agg_function,
                "result": _safe(val),
                "row_count": len(series),
            }


class CorrelationAnalysisTool(Tool):
    name = "correlation_analysis"
    description = "Compute correlation matrix for numeric columns in the dataset."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "columns": {"type": "array", "items": {"type": "string"}, "description": "Columns to correlate (numeric only). If empty, all numeric columns are used."},
            "method": {"type": "string", "enum": ["pearson", "spearman", "kendall"], "default": "pearson"},
        },
        "required": ["dataset_id"],
    }

    async def execute(self, dataset_id: str, columns: list[str] | None = None, method: str = "pearson") -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        num_df = df.select_dtypes(include=[np.number])
        if columns:
            valid = [c for c in columns if c in num_df.columns]
            if not valid:
                return {"error": "None of the specified columns are numeric"}
            num_df = num_df[valid]

        if num_df.empty or len(num_df.columns) < 2:
            return {"error": "Need at least 2 numeric columns for correlation"}

        corr = num_df.corr(method=method)
        # Convert to nested dict
        corr_dict = {}
        for col in corr.columns:
            corr_dict[col] = {c: _safe(v) for c, v in corr[col].items()}

        # Find top correlations
        pairs = []
        cols = list(corr.columns)
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                v = _safe(corr.iloc[i, j])
                if v is not None:
                    pairs.append({"col1": cols[i], "col2": cols[j], "correlation": v})
        pairs.sort(key=lambda x: abs(x["correlation"]), reverse=True)

        return {
            "method": method,
            "columns": list(corr.columns),
            "matrix": corr_dict,
            "top_correlations": pairs[:10],
        }


class FilterRowsTool(Tool):
    name = "filter_rows"
    description = "Filter dataset rows based on a column condition."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "column": {"type": "string"},
            "operator": {"type": "string", "enum": ["==", "!=", ">", ">=", "<", "<=", "contains", "startswith", "isnull", "notnull"]},
            "value": {"description": "Value to compare against (not needed for isnull/notnull)"},
            "output_dataset_id": {"type": "string", "description": "Store filtered result under this ID"},
        },
        "required": ["dataset_id", "column", "operator"],
    }

    async def execute(self, dataset_id: str, column: str, operator: str, value=None, output_dataset_id: str | None = None) -> dict:
        from app.tools.analysis.inspect_tools import register_dataset
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}
        if column not in df.columns:
            return {"error": f"Column '{column}' not found"}

        ops = {
            "==": lambda s, v: s == v,
            "!=": lambda s, v: s != v,
            ">": lambda s, v: s > v,
            ">=": lambda s, v: s >= v,
            "<": lambda s, v: s < v,
            "<=": lambda s, v: s <= v,
            "contains": lambda s, v: s.astype(str).str.contains(str(v), na=False),
            "startswith": lambda s, v: s.astype(str).str.startswith(str(v), na=False),
            "isnull": lambda s, v: s.isnull(),
            "notnull": lambda s, v: s.notnull(),
        }
        mask = ops[operator](df[column], value)
        filtered = df[mask].reset_index(drop=True)

        if output_dataset_id:
            register_dataset(output_dataset_id, filtered)

        return {
            "original_rows": len(df),
            "filtered_rows": len(filtered),
            "removed_rows": len(df) - len(filtered),
            "filter": f"{column} {operator} {value}",
            "output_dataset_id": output_dataset_id,
            "sample": filtered.head(5).fillna("").astype(str).to_dict(orient="records"),
        }


class SortDataTool(Tool):
    name = "sort_data"
    description = "Sort a dataset by one or more columns."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "columns": {"type": "array", "items": {"type": "string"}},
            "ascending": {"type": "array", "items": {"type": "boolean"}, "description": "Sort direction per column"},
            "top_n": {"type": "integer", "description": "Return only top N rows after sorting"},
        },
        "required": ["dataset_id", "columns"],
    }

    async def execute(self, dataset_id: str, columns: list[str], ascending: list[bool] | None = None, top_n: int | None = None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}
        missing = [c for c in columns if c not in df.columns]
        if missing:
            return {"error": f"Columns not found: {missing}. Available: {list(df.columns)}"}

        asc = ascending if ascending else [True] * len(columns)
        sorted_df = df.sort_values(by=columns, ascending=asc).reset_index(drop=True)
        if top_n:
            sorted_df = sorted_df.head(top_n)

        return {
            "sorted_by": columns,
            "ascending": asc,
            "row_count": len(sorted_df),
            "data": sorted_df.head(50).fillna("").astype(str).to_dict(orient="records"),
        }


class DescriptiveStatsTool(Tool):
    name = "descriptive_statistics"
    description = "Get comprehensive descriptive statistics for all numeric columns in the dataset."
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
        num_df = df.select_dtypes(include=[np.number])
        if num_df.empty:
            return {"error": "No numeric columns found"}
        desc = num_df.describe().to_dict()
        # Make JSON-safe
        clean = {}
        for col, stats in desc.items():
            clean[col] = {k: _safe(v) for k, v in stats.items()}
        return {"statistics": clean, "numeric_columns": list(num_df.columns)}


class DetectOutliersTool(Tool):
    name = "detect_outliers"
    description = "Detect outliers in numeric columns using IQR method."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "columns": {"type": "array", "items": {"type": "string"}, "description": "Columns to check (optional; defaults to all numeric)"},
            "iqr_multiplier": {"type": "number", "default": 1.5},
        },
        "required": ["dataset_id"],
    }

    async def execute(self, dataset_id: str, columns: list[str] | None = None, iqr_multiplier: float = 1.5) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        num_df = df.select_dtypes(include=[np.number])
        if columns:
            num_df = num_df[[c for c in columns if c in num_df.columns]]

        results = {}
        for col in num_df.columns:
            s = num_df[col].dropna()
            q1, q3 = s.quantile(0.25), s.quantile(0.75)
            iqr = q3 - q1
            lower = q1 - iqr_multiplier * iqr
            upper = q3 + iqr_multiplier * iqr
            mask = (s < lower) | (s > upper)
            outlier_values = s[mask].tolist()[:20]
            results[col] = {
                "outlier_count": int(mask.sum()),
                "outlier_pct": round(100.0 * mask.sum() / len(s), 2),
                "lower_bound": _safe(lower),
                "upper_bound": _safe(upper),
                "sample_outlier_values": [_safe(v) for v in outlier_values],
            }
        return {"dataset_id": dataset_id, "iqr_multiplier": iqr_multiplier, "columns": results}


class CalculateGrowthTool(Tool):
    name = "calculate_growth"
    description = "Calculate period-over-period growth rate for a numeric column grouped by a time/category column."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "date_column": {"type": "string", "description": "Column containing dates/periods"},
            "value_column": {"type": "string", "description": "Numeric column to aggregate"},
            "agg_function": {"type": "string", "enum": ["sum", "mean", "count"], "default": "sum"},
            "freq": {"type": "string", "enum": ["D", "W", "M", "Q", "Y"], "default": "M", "description": "Time frequency for grouping"},
        },
        "required": ["dataset_id", "date_column", "value_column"],
    }

    async def execute(self, dataset_id: str, date_column: str, value_column: str, agg_function: str = "sum", freq: str = "M") -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        for col in [date_column, value_column]:
            if col not in df.columns:
                return {"error": f"Column '{col}' not found"}

        try:
            df2 = df.copy()
            df2[date_column] = pd.to_datetime(df2[date_column], errors="coerce")
            df2 = df2.dropna(subset=[date_column])
            df2 = df2.set_index(date_column)

            grouped = df2[value_column].resample(freq).agg(agg_function)
            grouped = grouped.dropna()
            pct_change = grouped.pct_change() * 100

            records = []
            for period, val in grouped.items():
                growth = _safe(pct_change.get(period))
                records.append({
                    "period": str(period.date() if hasattr(period, "date") else period),
                    "value": _safe(val),
                    "growth_pct": round(growth, 2) if growth is not None else None,
                })

            return {
                "date_column": date_column,
                "value_column": value_column,
                "agg_function": agg_function,
                "frequency": freq,
                "periods": len(records),
                "data": records,
            }
        except Exception as e:
            return {"error": f"Growth calculation failed: {str(e)}"}
