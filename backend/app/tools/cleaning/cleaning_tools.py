"""Data cleaning tools: fill missing, remove duplicates, type conversion, etc."""
from __future__ import annotations
import pandas as pd
import numpy as np
from app.agent.tool_registry import Tool
from app.tools.analysis.inspect_tools import get_dataset, register_dataset


class DetectMissingValuesTool(Tool):
    name = "detect_missing_values"
    description = "Detect and summarize missing values across all columns in a dataset."
    input_schema = {
        "type": "object",
        "properties": {"dataset_id": {"type": "string"}},
        "required": ["dataset_id"],
    }

    async def execute(self, dataset_id: str) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        total = len(df)
        cols = []
        for col in df.columns:
            miss = int(df[col].isnull().sum())
            if miss:
                cols.append({
                    "column": col,
                    "missing_count": miss,
                    "missing_pct": round(100.0 * miss / total, 2),
                    "dtype": str(df[col].dtype),
                })
        cols.sort(key=lambda x: x["missing_count"], reverse=True)
        return {
            "total_rows": total,
            "columns_with_missing": len(cols),
            "total_missing_cells": sum(c["missing_count"] for c in cols),
            "columns": cols,
        }


class DetectDuplicatesTool(Tool):
    name = "detect_duplicates"
    description = "Detect duplicate rows in a dataset."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "subset_columns": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Columns to consider for duplication check (default: all columns)",
            },
        },
        "required": ["dataset_id"],
    }

    async def execute(self, dataset_id: str, subset_columns: list[str] | None = None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        subset = subset_columns if subset_columns else None
        dup_mask = df.duplicated(subset=subset, keep=False)
        dup_count = int(dup_mask.sum()) // 2 if subset is None else int(df.duplicated(subset=subset).sum())
        sample = df[df.duplicated(subset=subset, keep=False)].head(5).fillna("").astype(str).to_dict(orient="records")

        return {
            "total_rows": len(df),
            "duplicate_rows": dup_count,
            "duplicate_pct": round(100.0 * dup_count / len(df), 2),
            "subset_columns": subset_columns,
            "sample_duplicates": sample,
        }


class FillMissingValuesTool(Tool):
    name = "fill_missing_values"
    description = "Fill missing values in a column using a strategy: mean, median, mode, forward fill, backward fill, or a constant value."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "column": {"type": "string"},
            "strategy": {
                "type": "string",
                "enum": ["mean", "median", "mode", "ffill", "bfill", "constant"],
            },
            "constant_value": {"description": "Value to use when strategy is 'constant'"},
            "output_dataset_id": {"type": "string", "description": "Store result under this ID (default: overwrite)"},
        },
        "required": ["dataset_id", "column", "strategy"],
    }

    async def execute(self, dataset_id: str, column: str, strategy: str, constant_value=None, output_dataset_id: str | None = None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}
        if column not in df.columns:
            return {"error": f"Column '{column}' not found"}

        before = int(df[column].isnull().sum())
        df2 = df.copy()

        if strategy == "mean":
            df2[column] = df2[column].fillna(df2[column].mean())
        elif strategy == "median":
            df2[column] = df2[column].fillna(df2[column].median())
        elif strategy == "mode":
            mode_val = df2[column].mode()
            if len(mode_val):
                df2[column] = df2[column].fillna(mode_val[0])
        elif strategy == "ffill":
            df2[column] = df2[column].ffill()
        elif strategy == "bfill":
            df2[column] = df2[column].bfill()
        elif strategy == "constant":
            if constant_value is None:
                return {"error": "constant_value is required for strategy='constant'"}
            df2[column] = df2[column].fillna(constant_value)

        after = int(df2[column].isnull().sum())
        out_id = output_dataset_id or dataset_id
        register_dataset(out_id, df2)

        return {
            "column": column,
            "strategy": strategy,
            "filled_count": before - after,
            "remaining_missing": after,
            "output_dataset_id": out_id,
        }


class RemoveDuplicatesTool(Tool):
    name = "remove_duplicates"
    description = "Remove duplicate rows from a dataset. Requires user confirmation for large deletions."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "subset_columns": {"type": "array", "items": {"type": "string"}},
            "keep": {"type": "string", "enum": ["first", "last", "none"], "default": "first"},
            "output_dataset_id": {"type": "string"},
        },
        "required": ["dataset_id"],
    }

    async def execute(self, dataset_id: str, subset_columns: list[str] | None = None, keep: str = "first", output_dataset_id: str | None = None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        subset = subset_columns or None
        keep_val = False if keep == "none" else keep
        df2 = df.drop_duplicates(subset=subset, keep=keep_val).reset_index(drop=True)
        removed = len(df) - len(df2)

        out_id = output_dataset_id or dataset_id
        register_dataset(out_id, df2)

        return {
            "original_rows": len(df),
            "remaining_rows": len(df2),
            "removed_rows": removed,
            "keep_strategy": keep,
            "output_dataset_id": out_id,
        }


class ConvertDataTypeTool(Tool):
    name = "convert_data_type"
    description = "Convert a column to a different data type (int, float, string, datetime, boolean)."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "column": {"type": "string"},
            "target_type": {"type": "string", "enum": ["int", "float", "string", "datetime", "boolean"]},
            "output_dataset_id": {"type": "string"},
        },
        "required": ["dataset_id", "column", "target_type"],
    }

    async def execute(self, dataset_id: str, column: str, target_type: str, output_dataset_id: str | None = None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}
        if column not in df.columns:
            return {"error": f"Column '{column}' not found"}

        df2 = df.copy()
        errors_count = 0
        try:
            if target_type == "int":
                df2[column] = pd.to_numeric(df2[column], errors="coerce").astype("Int64")
                errors_count = int(df2[column].isnull().sum()) - int(df[column].isnull().sum())
            elif target_type == "float":
                df2[column] = pd.to_numeric(df2[column], errors="coerce")
            elif target_type == "string":
                df2[column] = df2[column].astype(str)
            elif target_type == "datetime":
                df2[column] = pd.to_datetime(df2[column], errors="coerce")
            elif target_type == "boolean":
                df2[column] = df2[column].map({"true": True, "false": False, "1": True, "0": False, 1: True, 0: False})
        except Exception as e:
            return {"error": f"Conversion failed: {str(e)}"}

        out_id = output_dataset_id or dataset_id
        register_dataset(out_id, df2)

        return {
            "column": column,
            "original_type": str(df[column].dtype),
            "new_type": str(df2[column].dtype),
            "conversion_errors": max(0, errors_count),
            "output_dataset_id": out_id,
        }


class NormalizeTextTool(Tool):
    name = "normalize_text"
    description = "Normalize text in a column: lowercase, strip whitespace, remove special characters, standardize."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "column": {"type": "string"},
            "operations": {
                "type": "array",
                "items": {"type": "string", "enum": ["lowercase", "uppercase", "strip", "remove_special", "title_case"]},
            },
            "output_dataset_id": {"type": "string"},
        },
        "required": ["dataset_id", "column", "operations"],
    }

    async def execute(self, dataset_id: str, column: str, operations: list[str], output_dataset_id: str | None = None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}
        if column not in df.columns:
            return {"error": f"Column '{column}' not found"}

        df2 = df.copy()
        s = df2[column].astype(str)
        for op in operations:
            if op == "lowercase":
                s = s.str.lower()
            elif op == "uppercase":
                s = s.str.upper()
            elif op == "strip":
                s = s.str.strip()
            elif op == "remove_special":
                s = s.str.replace(r"[^a-zA-Z0-9\s]", "", regex=True)
            elif op == "title_case":
                s = s.str.title()
        df2[column] = s

        out_id = output_dataset_id or dataset_id
        register_dataset(out_id, df2)
        return {"column": column, "operations": operations, "output_dataset_id": out_id}


class DropColumnsTool(Tool):
    name = "drop_columns"
    description = "Drop one or more columns from a dataset."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "columns": {"type": "array", "items": {"type": "string"}},
            "output_dataset_id": {"type": "string"},
        },
        "required": ["dataset_id", "columns"],
    }

    async def execute(self, dataset_id: str, columns: list[str], output_dataset_id: str | None = None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}
        missing = [c for c in columns if c not in df.columns]
        if missing:
            return {"error": f"Columns not found: {missing}"}
        df2 = df.drop(columns=columns).reset_index(drop=True)
        out_id = output_dataset_id or dataset_id
        register_dataset(out_id, df2)
        return {"dropped_columns": columns, "remaining_columns": list(df2.columns), "output_dataset_id": out_id}
