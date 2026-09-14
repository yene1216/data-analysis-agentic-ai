"""File-based dataset loaders with common interface."""
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import json
import os
from pathlib import Path
from typing import Optional
from app.core.exceptions import DatasetError


ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".json", ".parquet"}
MAX_FILE_SIZE_MB = 500


def validate_file(file_path: str, filename: str) -> None:
    """Validate file extension, size, and basic safety."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise DatasetError(f"File type '{ext}' is not supported. Allowed: {', '.join(ALLOWED_EXTENSIONS)}")
    
    size_mb = os.path.getsize(file_path) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise DatasetError(f"File size {size_mb:.1f}MB exceeds limit of {MAX_FILE_SIZE_MB}MB")


def load_file_to_dataframe(file_path: str, filename: str) -> pd.DataFrame:
    """Load any supported file type into a pandas DataFrame."""
    ext = Path(filename).suffix.lower()
    
    try:
        if ext == ".csv":
            # Try multiple encodings
            for encoding in ["utf-8", "latin-1", "cp1252"]:
                try:
                    df = pd.read_csv(file_path, encoding=encoding, low_memory=False)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise DatasetError("Could not decode CSV file with supported encodings")
        
        elif ext in (".xlsx", ".xls"):
            df = pd.read_excel(file_path, engine="openpyxl")
        
        elif ext == ".json":
            with open(file_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, list):
                df = pd.DataFrame(raw)
            elif isinstance(raw, dict):
                df = pd.DataFrame([raw])
            else:
                raise DatasetError("JSON file must contain an array or object")
        
        elif ext == ".parquet":
            df = pd.read_parquet(file_path)
        
        else:
            raise DatasetError(f"Unsupported file type: {ext}")
        
        return df
    
    except DatasetError:
        raise
    except Exception as e:
        raise DatasetError(f"Failed to load file: {str(e)}")


def dataframe_to_parquet(df: pd.DataFrame, output_path: str) -> None:
    """Persist a DataFrame as Parquet for fast re-loading."""
    df.to_parquet(output_path, index=False, engine="pyarrow")


def load_parquet(file_path: str) -> pd.DataFrame:
    """Load a persisted Parquet file."""
    return pd.read_parquet(file_path, engine="pyarrow")


def get_schema_from_dataframe(df: pd.DataFrame) -> dict:
    """Extract column schema info from a DataFrame."""
    columns = []
    for col in df.columns:
        dtype = str(df[col].dtype)
        sample_values = df[col].dropna().head(3).tolist()
        # Convert to JSON-serializable types
        sample_values = [str(v) if not isinstance(v, (int, float, bool, str)) else v for v in sample_values]
        
        columns.append({
            "name": col,
            "dtype": dtype,
            "nullable": bool(df[col].isnull().any()),
            "sample_values": sample_values,
        })
    
    return {
        "columns": columns,
        "row_count": len(df),
        "column_count": len(df.columns),
    }
