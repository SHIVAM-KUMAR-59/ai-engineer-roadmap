"""FastAPI application factory and lifecycle management."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.assistant import router as assistant_router
from app.api.expenses import router as expenses_router
from app.core.config import settings
from app.db.session import check_db_connection, engine


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Release pooled database connections during graceful shutdown."""
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    """Construct the API with routes, CORS, and sanitized error handling."""
    application = FastAPI(
        title="Spendwise Lite API", version="1.0.0", lifespan=lifespan
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Content-Type"],
    )
    application.include_router(expenses_router)
    application.include_router(assistant_router)

    @application.get("/api/health")
    async def health() -> dict[str, str]:
        """Report API health and the reachable database dependency."""
        if not await check_db_connection():
            return JSONResponse(
                status_code=503,
                content={"status": "unavailable", "database": "disconnected"},
            )
        return {"status": "ok", "database": "connected"}

    @application.exception_handler(SQLAlchemyError)
    async def database_error(_: Request, __: SQLAlchemyError) -> JSONResponse:
        """Return a safe generic database error without leaking SQL or credentials."""
        return JSONResponse(
            status_code=500, content={"detail": "Database operation failed"}
        )

    return application


app = create_app()
