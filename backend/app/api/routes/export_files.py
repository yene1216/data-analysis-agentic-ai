from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.core.config import settings


router = APIRouter(
    prefix="/artifacts",
    tags=["Artifacts"],
)


@router.get("/download/{file_path:path}")
async def download_artifact(file_path: str):
    base_dir = Path(settings.storage.path).resolve()

    requested_file = (base_dir / file_path).resolve()

    # Prevent paths such as ../../some_secret_file
    if not requested_file.is_relative_to(base_dir):
        raise HTTPException(
            status_code=403,
            detail="Invalid file path",
        )

    if not requested_file.is_file():
        raise HTTPException(
            status_code=404,
            detail="Artifact file not found",
        )

    return FileResponse(
        path=str(requested_file),
        filename=requested_file.name,
        media_type="application/octet-stream",
    )