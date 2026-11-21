"""HTTP entry point for the HireTrack backend."""

import logging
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
from app.reanalysis import router as reanalysis_router
from app.interview_workflow import router as interview_router
from app.resume_storage import ResumeStore, S3ResumeStore
from app.s3_client import build_s3_client
from app.candidate_access import candidate_access_configured, router as candidate_access_router
from app.candidate_access_delivery import CandidateCodeSender, SesCandidateCodeSender
from app import ses_client


logger = logging.getLogger(__name__)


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


def require_complete_storage_settings(settings: Settings) -> bool:
    """Return whether S3 resume storage is configured; reject half configuration.

    The message names the settings only, never their values.
    """

    configured = (settings.s3_region is not None, settings.s3_resume_bucket is not None)
    if any(configured) and not all(configured):
        raise ValueError("S3_REGION and S3_RESUME_BUCKET must be configured together")
    return all(configured)


def configured_resume_store(settings: Settings) -> ResumeStore | None:
    """Compose the reviewed S3 adapter from secret-free settings (DEL-02-02 / #85).

    Credentials come only from the AWS default chain (the runtime instance
    profile). A construction failure leaves storage unavailable, so upload
    endpoints answer with the existing safe 503 instead of provider details.
    """

    try:
        client = build_s3_client(settings.s3_region)
    except Exception:  # noqa: BLE001 - SDK/provider errors must not reach logs or HTTP
        logger.warning("Resume storage unavailable: S3 client construction failed")
        return None
    return S3ResumeStore(client, settings.s3_resume_bucket)


def close_candidate_ses_client(client) -> None:
    """Close only an owned SDK client, without exposing provider diagnostics."""
    try:
        close = getattr(client, "close", None)
        if close is not None:
            close()
    except Exception:  # noqa: BLE001 - shutdown must not disclose SDK values
        logger.warning("Candidate access: SES client shutdown failed")


def configured_candidate_code_sender(settings: Settings) -> SesCandidateCodeSender | None:
    """Compose the reviewed sender only after complete candidate-access opt-in."""
    if (
        not candidate_access_configured(settings)
        or settings.ses_region is None
        or settings.ses_sender_email is None
    ):
        return None
    client = None
    try:
        client = ses_client.build_ses_client(settings.ses_region)
        return SesCandidateCodeSender(client, str(settings.ses_sender_email))
    except Exception:  # noqa: BLE001 - construction errors may contain secrets
        logger.warning("Candidate access unavailable: SES sender construction failed")
        if client is not None:
            close_candidate_ses_client(client)
        return None


def create_app(settings: Settings | None = None, *, resume_store: ResumeStore | None = None, candidate_code_sender: CandidateCodeSender | None = None) -> FastAPI:
    """Build the app without making a database connection at import time."""

    runtime_settings = settings or get_settings()
    # Fail at startup on half-configured storage; absent storage stays a 503.
    storage_configured = require_complete_storage_settings(runtime_settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = runtime_settings
        app.state.resume_store = resume_store
        if resume_store is None and storage_configured:
            app.state.resume_store = await run_in_threadpool(
                configured_resume_store, runtime_settings
            )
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

        owned_candidate_sender = None
        try:
            if (
                candidate_code_sender is None
                and app.state.mongo_database is not None
                and candidate_access_configured(runtime_settings)
            ):
                owned_candidate_sender = await run_in_threadpool(
                    configured_candidate_code_sender, runtime_settings
                )
                app.state.candidate_code_sender = owned_candidate_sender
            yield
        finally:
            if owned_candidate_sender is not None:
                await run_in_threadpool(
                    close_candidate_ses_client, owned_candidate_sender.client
                )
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
    app.include_router(reanalysis_router, prefix=runtime_settings.api_prefix)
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
