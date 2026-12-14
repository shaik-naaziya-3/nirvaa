from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class NirvaaError(Exception):
    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        code: str = "nirvaa_error",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


class AuthenticationError(NirvaaError):
    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(message, status.HTTP_401_UNAUTHORIZED, "authentication_error")


class AuthorizationError(NirvaaError):
    def __init__(self, message: str = "Not authorized to perform this action") -> None:
        super().__init__(message, status.HTTP_403_FORBIDDEN, "authorization_error")


class NotFoundError(NirvaaError):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, status.HTTP_404_NOT_FOUND, "not_found")


class StateTransitionError(NirvaaError):
    def __init__(self, message: str = "Invalid safety session transition") -> None:
        super().__init__(message, status.HTTP_409_CONFLICT, "invalid_state_transition")


class ConflictError(NirvaaError):
    def __init__(self, message: str = "Resource conflict") -> None:
        super().__init__(message, status.HTTP_409_CONFLICT, "conflict")


class RateLimitError(NirvaaError):
    def __init__(self, message: str = "Too many requests. Please slow down.") -> None:
        super().__init__(message, status.HTTP_429_TOO_MANY_REQUESTS, "rate_limit_exceeded")


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(NirvaaError)
    async def nirvaa_error_handler(_: Request, exc: NirvaaError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                }
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "Request validation failed",
                    "details": exc.errors(),
                }
            },
        )
