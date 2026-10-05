"""HTTP entry point for the HireTrack backend."""

from contextlib import asynccontextmanager
from typing import AsyncIterator, Literal

from fastapi import FastAPI, Request, status
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from app.config import Settings, get_settings


class DatabaseHealth(BaseModel):
    status: Literal["connected", "not_configured", "unavailable"]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    database: DatabaseHealth


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the app without making a database connection at import time."""

    runtime_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = runtime_settings
        app.state.mongo_client = None

        if runtime_settings.mongodb_uri is not None:
            app.state.mongo_client = MongoClient(
                runtime_settings.mongodb_uri.get_secret_value(),
                serverSelectionTimeoutMS=2_000,
                connectTimeoutMS=2_000,
            )

        yield

        if app.state.mongo_client is not None:
            app.state.mongo_client.close()

    app = FastAPI(
        title="HireTrack API",
        version="0.1.0",
        description="AI-assisted ATS API. AI outputs are advisory only.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=runtime_settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.get(f"{runtime_settings.api_prefix}/health", response_model=HealthResponse)
    async def health(request: Request) -> HealthResponse:
        """Expose API and Atlas connectivity without leaking connection details."""

        mongo_client = request.app.state.mongo_client
        if mongo_client is None:
            return HealthResponse(
                status="degraded", database=DatabaseHealth(status="not_configured")
            )

        try:
            await run_in_threadpool(mongo_client.admin.command, "ping")
        except PyMongoError:
            return HealthResponse(
                status="degraded", database=DatabaseHealth(status="unavailable")
            )

        return HealthResponse(status="ok", database=DatabaseHealth(status="connected"))

    @app.get(f"{runtime_settings.api_prefix}", tags=["System"])
    async def api_root() -> dict[str, str]:
        return {
            "name": runtime_settings.app_name,
            "documentation": "/docs",
            "health": f"{runtime_settings.api_prefix}/health",
        }

    return app


app = create_app()
