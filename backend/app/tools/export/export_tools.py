"""Export tools: CSV, Excel, Parquet."""
from __future__ import annotations
import os
import uuid
import pandas as pd
from app.agent.tool_registry import Tool
from app.tools.analysis.inspect_tools import get_dataset
from app.core.config import settings


def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


class ExportCSVTool(Tool):
    name = "export_csv"
    description = "Export a dataset (or filtered result) to a CSV file for download."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "filename": {"type": "string", "description": "Output filename (without extension)"},
        },
        "required": ["dataset_id"],
    }

    async def execute(self, dataset_id: str, filename: str | None = None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        out_dir = os.path.join(settings.storage.path, "exports")
        _ensure_dir(out_dir)
        fname = (filename or f"export_{dataset_id}") + ".csv"
        # Sanitize filename
        fname = "".join(c for c in fname if c.isalnum() or c in "._-")
        fpath = os.path.join(out_dir, fname)
        df.to_csv(fpath, index=False)

        return {
            "artifact_type": "csv",
            "filename": fname,
            "file_path": fpath,
            "row_count": len(df),
            "column_count": len(df.columns),
            "download_key": f"exports/{fname}",
        }


class ExportExcelTool(Tool):
    name = "export_excel"
    description = "Export a dataset to an Excel (.xlsx) file for download."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "filename": {"type": "string"},
            "sheet_name": {"type": "string", "default": "Sheet1"},
        },
        "required": ["dataset_id"],
    }

    async def execute(self, dataset_id: str, filename: str | None = None, sheet_name: str = "Sheet1") -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        out_dir = os.path.join(settings.storage.path, "exports")
        _ensure_dir(out_dir)
        fname = (filename or f"export_{dataset_id}") + ".xlsx"
        fname = "".join(c for c in fname if c.isalnum() or c in "._-")
        fpath = os.path.join(out_dir, fname)
        df.to_excel(fpath, index=False, sheet_name=sheet_name, engine="openpyxl")

        return {
            "artifact_type": "excel",
            "filename": fname,
            "file_path": fpath,
            "row_count": len(df),
            "column_count": len(df.columns),
            "download_key": f"exports/{fname}",
        }


class ExportParquetTool(Tool):
    name = "export_parquet"
    description = "Export a dataset to a Parquet file (columnar format, efficient for large datasets)."
    input_schema = {
        "type": "object",
        "properties": {
            "dataset_id": {"type": "string"},
            "filename": {"type": "string"},
        },
        "required": ["dataset_id"],
    }

    async def execute(self, dataset_id: str, filename: str | None = None) -> dict:
        df = get_dataset(dataset_id)
        if df is None:
            return {"error": f"Dataset '{dataset_id}' not found"}

        out_dir = os.path.join(settings.storage.path, "exports")
        _ensure_dir(out_dir)
        fname = (filename or f"export_{dataset_id}") + ".parquet"
        fname = "".join(c for c in fname if c.isalnum() or c in "._-")
        fpath = os.path.join(out_dir, fname)
        df.to_parquet(fpath, index=False, engine="pyarrow")

        return {
            "artifact_type": "parquet",
            "filename": fname,
            "file_path": fpath,
            "row_count": len(df),
            "column_count": len(df.columns),
            "download_key": f"exports/{fname}",
        }
