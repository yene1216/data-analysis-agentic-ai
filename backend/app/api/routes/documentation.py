from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates
from pathlib import Path

router = APIRouter(
    prefix="/documentation",
    tags=["Documentation"]
)

templates = Jinja2Templates(directory=Path(__file__).parent.parent.parent / "templates")

@router.get("", include_in_schema=False)
async def serve_docs(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="docs.html",
        context={
            "title": "Vexa Documentation",
        }
    )