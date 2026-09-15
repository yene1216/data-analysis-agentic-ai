"""Main FastAPI application entry point."""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.core.exceptions import AppException
from app.database.connections.db import create_tables
from app.tools.registry_bootstrap import register_all_tools

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    logger.info("startup", app=settings.app_name)
    os.makedirs(settings.storage.path, exist_ok=True)
    os.makedirs(os.path.join(settings.storage.path, "exports"), exist_ok=True)

    # Create DB tables (dev mode; use Alembic for prod migrations)
    try:
        await create_tables()
        logger.info("database_tables_created")
    except Exception as e:
        logger.warning("database_init_warning", error=str(e))

    # Register all agent tools
    register_all_tools()
    logger.info("tools_registered")

    yield

    logger.info("shutdown")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.message})


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error("unhandled_exception", error=str(exc), path=request.url.path)
    return JSONResponse(status_code=500, content={"error": "Internal server error"})


# Routes
from app.api.routes import auth, workspaces, datasets, chat, export_files, documentation

app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(workspaces.router, prefix=settings.api_prefix)
app.include_router(datasets.router, prefix=settings.api_prefix)
app.include_router(chat.router, prefix=settings.api_prefix)
app.include_router(export_files.router, prefix=settings.api_prefix)
app.include_router(documentation.router, prefix=settings.api_prefix)


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": settings.app_version}


@app.get("/api/v1/tools")
async def list_tools():
    """List all registered agent tools."""
    from app.agent.tool_registry import tool_registry
    return {"tools": [{"name": t.name, "description": t.description} for t in tool_registry.all_tools()]}
