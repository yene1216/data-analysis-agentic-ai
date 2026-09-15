from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

router = APIRouter(
    prefix="/documentation",
    tags=["Documentation"]
)

templates = Jinja2Templates(directory="app/templates")

@router.get("", include_in_schema=False)
async def serve_docs(request: Request):
    return templates.TemplateResponse(
        "docs.html",
        {
            "request": request,
            "title": "Vexa Documentation",
        }
    )