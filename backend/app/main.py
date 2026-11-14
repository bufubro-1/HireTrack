"""HTTP entry point for the HireTrack backend."""

from contextlib import asynccontextmanager
from typing import AsyncIterator, Literal

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.config import Settings, get_settings
from app.recruitment import router as recruitment_router
from app.applications import router as applications_router
from app.application_workflow import router as workflow_router
from app.interview_workflow import router as interview_router
from app.resume_storage import ResumeStore
from app.candidate_access import router as candidate_access_router
from app.candidate_access_delivery import CandidateCodeSender


class DatabaseHealth(BaseModel):
    status: Literal["connected", "not_configured", "unavailable"]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    database: DatabaseHealth


def get_database(request: Request) -> Database:
    """Provide the configured database to routes added in later weeks."""

    database = request.app.state.mongo_database
    if database is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        )
    return database


def create_app(settings: Settings | None = None, *, resume_store: ResumeStore | None = None, candidate_code_sender: CandidateCodeSender | None = None) -> FastAPI:
    """Build the app without making a database connection at import time."""

    runtime_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = runtime_settings
        app.state.resume_store = resume_store
        app.state.candidate_code_sender = candidate_code_sender
        app.state.candidate_access_indexes_ready = False
        app.state.mongo_client = None
        app.state.mongo_database = None

        if runtime_settings.mongodb_uri is not None:
            client = None
            try:
                client = MongoClient(
                    runtime_settings.mongodb_uri.get_secret_value(),
                    serverSelectionTimeoutMS=2_000,
                    connectTimeoutMS=2_000,
                )
                app.state.mongo_database = client[runtime_settings.mongodb_database]
                app.state.mongo_client = client
            except (PyMongoError, ValueError):
                # Never include URI or driver error details in public diagnostics.
                if client is not None:
                    client.close()
                app.state.mongo_client = None
                app.state.mongo_database = None

        try:
            yield
        finally:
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
        allow_headers=["Authorization", "Content-Type", "X-Application-Upload-Secret", "X-Upload-Completion-Token"],
    )
    app.include_router(recruitment_router, prefix=runtime_settings.api_prefix)
    app.include_router(applications_router, prefix=runtime_settings.api_prefix)
    app.include_router(workflow_router, prefix=runtime_settings.api_prefix)
    app.include_router(interview_router, prefix=runtime_settings.api_prefix)
    app.include_router(candidate_access_router, prefix=runtime_settings.api_prefix)

    @app.middleware("http")
    async def candidate_no_store(request: Request, call_next):
        response = await call_next(request)
        if (request.url.path in {f"{runtime_settings.api_prefix}/candidate-access-requests", f"{runtime_settings.api_prefix}/candidate-access-sessions"}
                or request.url.path.endswith("/candidate-view")):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(PyMongoError)
    async def safe_database_error(request: Request, exc: PyMongoError):
        return JSONResponse(status_code=503, content={"detail": "Database unavailable"})

    @app.exception_handler(RequestValidationError)
    async def safe_validation_error(request: Request, exc: RequestValidationError):
        if (request.url.path in {f"{runtime_settings.api_prefix}/auth/login", f"{runtime_settings.api_prefix}/users", f"{runtime_settings.api_prefix}/candidate-access-requests", f"{runtime_settings.api_prefix}/candidate-access-sessions"}
                or request.url.path.startswith(f"{runtime_settings.api_prefix}/applications")):
            return JSONResponse(status_code=422, content={"detail": "Invalid request"})
        return await request_validation_exception_handler(request, exc)

    @app.get(f"{runtime_settings.api_prefix}/health", response_model=HealthResponse)
    async def health(request: Request) -> HealthResponse:
        """Expose API and Atlas connectivity without leaking connection details."""

        mongo_client = request.app.state.mongo_client
        if mongo_client is None:
            return HealthResponse(
                status="degraded",
                database=DatabaseHealth(
                    status=(
                        "not_configured"
                        if runtime_settings.mongodb_uri is None
                        else "unavailable"
                    )
                ),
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
