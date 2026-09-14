"""Visualization tools — return structured chart specs (not HTML), rendered by frontend."""
from __future__ import annotations
import pandas as pd
import numpy as np
from app.agent.tool_registry import Tool
from app.tools.analysis.inspect_tools import get_dataset


def _safe(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return None if np.isnan(v) or np.isinf(v) else float(v)
    if isinstance(v, float) and (np.isnan(v) or np.isinf(v)):
        return None
    return v


def _clean_records(records: list[dict]) -> list[dict]:
    """Make records JSON-safe."""
    clean = []
    for row in records:
        clean.append({k: (_safe(v) if isinstance(v, (np.integer, np.floating, float)) else (str(v) if not isinstance(v, (str, bool, type(None))) else v)) for k, v in row.items()})
    return clean


class CreateBarChartTool(Tool):
    name = "create_bar_chart"
    description = "Create a bar chart from dataset columns. Returns a structured chart specification."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "x_column": {"type": "string", "description": "Column for x-axis (categories)"},
            "y_column": {"type": "string", "description": "Column for y-axis (values)"},
            "title": {"type": "string"},
            "agg_function": {"type": "string", "enum": ["sum", "mean", "count", "max", "min"], "default": "sum"},
            "top_n": {"type": "integer", "default": 20},
            "color_column": {"type": "string", "description": "Optional column for color grouping"},
        },
        "required": ["dataset_id", "x_column", "y_column", "title"],
    }

    async def execute(self, dataset_id: str, x_column: str, y_column: str, title: str, agg_function: str = "sum", top_n: int = 20, color_column: str | None = None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}
        for col in [x_column, y_column]:
            if col not in df.columns:
                return {"error": f"Column '{col}' not found. Available: {list(df.columns)}"}

        group_cols = [x_column] if not color_column else [x_column, color_column]
        agg_df = df.groupby(group_cols)[y_column].agg(agg_function).reset_index()
        agg_df.columns = group_cols + [y_column]
        agg_df = agg_df.sort_values(y_column, ascending=False).head(top_n)

        return {
            "artifact_type": "chart",
            "chart_type": "bar",
            "title": title,
            "x_column": x_column,
            "y_column": y_column,
            "color_column": color_column,
            "agg_function": agg_function,
            "data": _clean_records(agg_df.to_dict(orient="records")),
        }


class CreateLineChartTool(Tool):
    name = "create_line_chart"
    description = "Create a line chart, ideal for time series or trend data."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "x_column": {"type": "string", "description": "Column for x-axis (usually date/time)"},
            "y_column": {"type": "string", "description": "Column(s) for y-axis (comma-separated for multiple lines)"},
            "title": {"type": "string"},
            "agg_function": {"type": "string", "enum": ["sum", "mean", "count", "max", "min"], "default": "sum"},
            "color_column": {"type": "string"},
        },
        "required": ["dataset_id", "x_column", "y_column", "title"],
    }

    async def execute(self, dataset_id: str, x_column: str, y_column: str, title: str, agg_function: str = "sum", color_column: str | None = None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        y_cols = [c.strip() for c in y_column.split(",")]
        for col in [x_column] + y_cols:
            if col not in df.columns:
                return {"error": f"Column '{col}' not found"}

        # Try date sorting
        try:
            df2 = df.copy()
            df2["__x_sort"] = pd.to_datetime(df2[x_column], errors="coerce")
            df2 = df2.sort_values("__x_sort")
        except Exception:
            df2 = df.copy()

        group_cols = [x_column] if not color_column else [x_column, color_column]
        agg_df = df2.groupby(group_cols)[y_cols].agg(agg_function).reset_index()

        return {
            "artifact_type": "chart",
            "chart_type": "line",
            "title": title,
            "x_column": x_column,
            "y_column": y_column,
            "color_column": color_column,
            "data": _clean_records(agg_df.to_dict(orient="records")),
        }


class CreateScatterPlotTool(Tool):
    name = "create_scatter_plot"
    description = "Create a scatter plot to explore relationships between two numeric variables."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "x_column": {"type": "string"},
            "y_column": {"type": "string"},
            "title": {"type": "string"},
            "color_column": {"type": "string"},
            "sample_size": {"type": "integer", "default": 1000},
        },
        "required": ["dataset_id", "x_column", "y_column", "title"],
    }

    async def execute(self, dataset_id: str, x_column: str, y_column: str, title: str, color_column: str | None = None, sample_size: int = 1000) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}
        for col in [x_column, y_column]:
            if col not in df.columns:
                return {"error": f"Column '{col}' not found"}

        cols = [x_column, y_column]
        if color_column and color_column in df.columns:
            cols.append(color_column)

        sample = df[cols].dropna().sample(min(sample_size, len(df)), random_state=42)

        return {
            "artifact_type": "chart",
            "chart_type": "scatter",
            "title": title,
            "x_column": x_column,
            "y_column": y_column,
            "color_column": color_column,
            "data": _clean_records(sample.to_dict(orient="records")),
        }


class CreateHistogramTool(Tool):
    name = "create_histogram"
    description = "Create a histogram to show the distribution of a numeric column."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "column": {"type": "string"},
            "title": {"type": "string"},
            "bins": {"type": "integer", "default": 30},
        },
        "required": ["dataset_id", "column", "title"],
    }

    async def execute(self, dataset_id: str, column: str, title: str, bins: int = 30) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}
        if column not in df.columns:
            return {"error": f"Column '{column}' not found"}

        series = df[column].dropna()
        if not pd.api.types.is_numeric_dtype(series):
            return {"error": f"Column '{column}' is not numeric"}

        counts, bin_edges = np.histogram(series, bins=bins)
        data = [
            {"bin_start": _safe(bin_edges[i]), "bin_end": _safe(bin_edges[i + 1]), "count": int(counts[i])}
            for i in range(len(counts))
        ]

        return {
            "artifact_type": "chart",
            "chart_type": "histogram",
            "title": title,
            "column": column,
            "data": data,
            "stats": {
                "min": _safe(series.min()),
                "max": _safe(series.max()),
                "mean": _safe(series.mean()),
                "std": _safe(series.std()),
            },
        }


class CreateHeatmapTool(Tool):
    name = "create_heatmap"
    description = "Create a correlation heatmap for numeric columns."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "title": {"type": "string"},
            "columns": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["dataset_id", "title"],
    }

    async def execute(self, dataset_id: str, title: str, columns: list[str] | None = None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        num_df = df.select_dtypes(include=[np.number])
        if columns:
            num_df = num_df[[c for c in columns if c in num_df.columns]]

        if len(num_df.columns) < 2:
            return {"error": "Need at least 2 numeric columns for a heatmap"}

        corr = num_df.corr()
        data = []
        for col_a in corr.columns:
            for col_b in corr.columns:
                val = _safe(corr.loc[col_a, col_b])
                data.append({"x": col_a, "y": col_b, "value": val})

        return {
            "artifact_type": "chart",
            "chart_type": "heatmap",
            "title": title,
            "columns": list(corr.columns),
            "data": data,
        }


class CreateBoxPlotTool(Tool):
    name = "create_box_plot"
    description = "Create a box plot to visualize distribution and outliers for numeric columns."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "columns": {"type": "array", "items": {"type": "string"}},
            "title": {"type": "string"},
            "group_by": {"type": "string", "description": "Optional categorical column for grouping"},
        },
        "required": ["dataset_id", "columns", "title"],
    }

    async def execute(self, dataset_id: str, columns: list[str], title: str, group_by: str | None = None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        data = []
        for col in columns:
            if col not in df.columns:
                continue
            series = df[col].dropna()
            if not pd.api.types.is_numeric_dtype(series):
                continue
            q1, q3 = series.quantile(0.25), series.quantile(0.75)
            iqr = q3 - q1
            data.append({
                "column": col,
                "min": _safe(series.min()),
                "q1": _safe(q1),
                "median": _safe(series.median()),
                "q3": _safe(q3),
                "max": _safe(series.max()),
                "mean": _safe(series.mean()),
                "outlier_count": int(((series < q1 - 1.5 * iqr) | (series > q3 + 1.5 * iqr)).sum()),
            })

        return {
            "artifact_type": "chart",
            "chart_type": "boxplot",
            "title": title,
            "data": data,
        }
