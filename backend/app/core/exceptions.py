"""Domain exceptions and safe FastAPI exception handlers."""

from __future__ import annotations

from app.core.logging import get_logger
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = get_logger(__name__)


class FinBaseError(Exception):
    """Base domain exception with safe client-facing error metadata."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    error_code: str = "INTERNAL_ERROR"

    def __init__(self, message: str, *, error_code: str | None = None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if error_code is not None:
            self.error_code = error_code
        if status_code is not None:
            self.status_code = status_code


class ConfigurationError(FinBaseError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    error_code = "CONFIGURATION_ERROR"


class LLMProviderError(FinBaseError):
    status_code = status.HTTP_502_BAD_GATEWAY
    error_code = "LLM_PROVIDER_ERROR"


class VectorStoreError(FinBaseError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    error_code = "VECTOR_STORE_ERROR"


class EmbeddingMismatchError(VectorStoreError):
    error_code = "EMBEDDING_MODEL_MISMATCH"


class ResourceNotFoundError(FinBaseError):
    status_code = status.HTTP_404_NOT_FOUND
    error_code = "NOT_FOUND"


class AuthorizationError(FinBaseError):
    status_code = status.HTTP_401_UNAUTHORIZED
    error_code = "UNAUTHORIZED"


class InputValidationError(FinBaseError):
    status_code = status.HTTP_400_BAD_REQUEST
    error_code = "INVALID_INPUT"


def register_exception_handlers(app: FastAPI) -> None:
    """Attach safe, structured JSON error handlers that never leak stack traces."""

    @app.exception_handler(FinBaseError)
    async def handle_finbase_error(_request: Request, exc: FinBaseError) -> JSONResponse:
        logger.warning("Domain error [%s]: %s", exc.error_code, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.error_code, "message": exc.message}},
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
        details = [
            {"field": ".".join(str(loc) for loc in err["loc"]), "message": err["msg"]}
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Request validation failed.",
                    "details": details,
                }
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server exception: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An unexpected error occurred while processing your request.",
                }
            },
        )
