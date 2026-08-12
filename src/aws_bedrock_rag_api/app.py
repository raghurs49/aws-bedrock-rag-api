import logging
import secrets
import time
import uuid
from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse

from .bedrock import BedrockService
from .config import Settings, get_settings
from .logging import configure_logging
from .models import HealthResponse, IngestionJobResponse, QueryRequest, QueryResponse

logger = logging.getLogger(__name__)


def require_api_key(
    settings: Annotated[Settings, Depends(get_settings)],
    x_api_key: str | None = Header(default=None),
) -> None:
    if x_api_key is None or not secrets.compare_digest(x_api_key, settings.api_key):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")


def get_bedrock_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> BedrockService:
    return BedrockService(settings)


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(settings.log_level)
    app = FastAPI(
        title="AWS Bedrock RAG API",
        version="0.1.0",
        description="Authenticated gateway for grounded generation with Bedrock Knowledge Bases.",
    )

    @app.middleware("http")
    async def request_logging(request: Request, call_next: Callable) -> Response:
        started = time.perf_counter()
        request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        try:
            response = await call_next(request)
        except Exception:
            logger.exception(
                "request_failed",
                extra={"request_id": request_id, "path": request.url.path},
            )
            return JSONResponse(status_code=500, content={"detail": "Internal server error"})
        response.headers["x-request-id"] = request_id
        logger.info(
            "request_completed",
            extra={
                "request_id": request_id,
                "path": request.url.path,
                "latency_ms": round((time.perf_counter() - started) * 1000, 2),
                "status_code": response.status_code,
            },
        )
        return response

    @app.get("/health", response_model=HealthResponse, tags=["operations"])
    def health() -> HealthResponse:
        return HealthResponse()

    @app.post(
        "/v1/query",
        response_model=QueryResponse,
        dependencies=[Depends(require_api_key)],
        tags=["rag"],
    )
    def query(
        payload: QueryRequest,
        service: Annotated[BedrockService, Depends(get_bedrock_service)],
    ) -> QueryResponse:
        return service.query(payload.question, payload.session_id)

    @app.post(
        "/v1/ingestion-jobs",
        response_model=IngestionJobResponse,
        status_code=status.HTTP_202_ACCEPTED,
        dependencies=[Depends(require_api_key)],
        tags=["ingestion"],
    )
    def start_ingestion(
        service: Annotated[BedrockService, Depends(get_bedrock_service)],
    ) -> IngestionJobResponse:
        return service.start_ingestion()

    return app


app = create_app()
