"""Dataset upload, listing, profiling routes."""
from __future__ import annotations
import os
import uuid
import shutil
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database.connections.db import get_db
from app.database.models.models import User, Workspace, Dataset, DatasetStatus
from app.database.models.base import generate_uuid
from app.schemas.schemas import DatasetResponse, DatasetListResponse
from app.api.dependencies import get_current_user
from app.data.loaders.file_loader import validate_file, load_file_to_dataframe, dataframe_to_parquet, get_schema_from_dataframe
from app.data.profilers.profiler import profile_dataframe
from app.tools.analysis.inspect_tools import register_dataset
from app.core.config import settings
from app.core.logging import get_logger

router = APIRouter(prefix="/datasets", tags=["datasets"])
logger = get_logger(__name__)

ALLOWED_TYPES = {
    "text/csv", "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/json", "application/octet-stream",
}


async def _process_dataset(dataset_id: str, file_path: str, filename: str, db_url: str):
    """Background task: load, profile, and update dataset record."""
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
    from app.core.config import settings

    engine = create_async_engine(settings.database.url)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with SessionLocal() as db:
        try:
            df = load_file_to_dataframe(file_path, filename)
            profile = profile_dataframe(df)
            schema_info = get_schema_from_dataframe(df)

            # Save as Parquet for fast re-loading
            parquet_path = file_path.rsplit(".", 1)[0] + ".parquet"
            dataframe_to_parquet(df, parquet_path)

            # Register in memory cache
            register_dataset(dataset_id, df)

            # Update DB record
            result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
            dataset = result.scalar_one_or_none()
            if dataset:
                dataset.status = DatasetStatus.READY
                dataset.row_count = len(df)
                dataset.column_count = len(df.columns)
                dataset.schema_info = schema_info
                dataset.profile = profile
                dataset.quality_score = profile.get("quality", {}).get("score", 0.0)
                await db.commit()
                logger.info("dataset_processed", dataset_id=dataset_id, rows=len(df))
        except Exception as e:
            logger.error("dataset_processing_failed", dataset_id=dataset_id, error=str(e))
            result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
            dataset = result.scalar_one_or_none()
            if dataset:
                dataset.status = DatasetStatus.ERROR
                dataset.error_message = str(e)
                await db.commit()
        finally:
            await engine.dispose()


@router.post("/upload", response_model=DatasetResponse, status_code=201)
async def upload_dataset(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    workspace_id: str = Form(...),
    name: str = Form(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Verify workspace ownership
    ws_result = await db.execute(select(Workspace).where(Workspace.id == workspace_id, Workspace.owner_id == current_user.id))
    if not ws_result.scalar_one_or_none():
        raise HTTPException(403, "Workspace not found or access denied")

    # Validate extension
    filename = file.filename or "upload"
    ext = Path(filename).suffix.lower()
    if ext not in {".csv", ".xlsx", ".xls", ".json", ".parquet"}:
        raise HTTPException(400, f"File type '{ext}' not supported")

    # Save to disk
    upload_dir = os.path.join(settings.storage.path, workspace_id)
    os.makedirs(upload_dir, exist_ok=True)
    dataset_id = generate_uuid()
    safe_filename = f"{dataset_id}{ext}"
    file_path = os.path.join(upload_dir, safe_filename)

    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    file_size = os.path.getsize(file_path)

    # Create DB record
    dataset = Dataset(
        id=dataset_id,
        workspace_id=workspace_id,
        name=name or filename,
        original_filename=filename,
        source_type=ext.lstrip("."),
        file_path=file_path,
        status=DatasetStatus.PROCESSING,
        file_size_bytes=file_size,
    )
    db.add(dataset)
    await db.commit()
    await db.refresh(dataset)

    # Process in background
    background_tasks.add_task(_process_dataset, dataset_id, file_path, filename, settings.database.url)

    return dataset


@router.get("", response_model=DatasetListResponse)
async def list_datasets(
    workspace_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Verify workspace
    ws_result = await db.execute(select(Workspace).where(Workspace.id == workspace_id, Workspace.owner_id == current_user.id))
    if not ws_result.scalar_one_or_none():
        raise HTTPException(403, "Workspace not found")

    result = await db.execute(
        select(Dataset).where(Dataset.workspace_id == workspace_id).order_by(Dataset.created_at.desc())
    )
    datasets = result.scalars().all()
    return DatasetListResponse(datasets=datasets, total=len(datasets))


@router.get("/{dataset_id}", response_model=DatasetResponse)
async def get_dataset_info(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(404, "Dataset not found")

    # Verify via workspace
    ws_result = await db.execute(select(Workspace).where(Workspace.id == dataset.workspace_id, Workspace.owner_id == current_user.id))
    if not ws_result.scalar_one_or_none():
        raise HTTPException(403, "Access denied")

    # Ensure loaded in memory
    from app.tools.analysis.inspect_tools import get_dataset
    from app.data.loaders.file_loader import load_file_to_dataframe, load_parquet
    if get_dataset(dataset_id) is None and dataset.file_path:
        try:
            parquet_path = dataset.file_path.rsplit(".", 1)[0] + ".parquet"
            if os.path.exists(parquet_path):
                df = load_parquet(parquet_path)
            else:
                df = load_file_to_dataframe(dataset.file_path, dataset.original_filename or "")
            register_dataset(dataset_id, df)
        except Exception as e:
            logger.warning("dataset_reload_failed", dataset_id=dataset_id, error=str(e))

    return dataset


@router.get("/{dataset_id}/profile")
async def get_dataset_profile(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    dataset = result.scalar_one_or_none()
    if not dataset:
        raise HTTPException(404, "Dataset not found")

    if dataset.profile:
        return dataset.profile

    # Re-compute if missing
    from app.tools.analysis.inspect_tools import get_dataset as mem_get
    df = mem_get(dataset_id)
    if df is None:
        raise HTTPException(400, "Dataset not loaded in memory. Re-upload or fetch it first.")
    return profile_dataframe(df)


@router.get("/{dataset_id}/preview")
async def preview_dataset(
    dataset_id: str,
    rows: int = 50,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.tools.analysis.inspect_tools import get_dataset as mem_get
    df = mem_get(dataset_id)
    if df is None:
        raise HTTPException(400, "Dataset not available")

    sample = df.head(rows).fillna("").astype(str).to_dict(orient="records")
    return {
        "dataset_id": dataset_id,
        "columns": list(df.columns),
        "dtypes": {col: str(df[col].dtype) for col in df.columns},
        "row_count": len(df),
        "preview_rows": len(sample),
        "data": sample,
    }
