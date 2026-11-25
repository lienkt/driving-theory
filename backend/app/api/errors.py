"""Turn every error into the standard body: {"error": {"code", "message", "details"}}."""

from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas.error import ErrorDetail, ErrorResponse
from app.services.errors import NotFoundError

# Stable, snake_case codes for the statuses this read-only API returns.
CODES: dict[int, str] = {
    404: "not_found",
    405: "method_not_allowed",
    422: "validation_error",
    500: "internal_error",
}


def _body(status: int, message: str, details: object = None) -> JSONResponse:
    code = CODES.get(status, HTTPStatus(status).phrase.lower().replace(" ", "_"))
    payload = ErrorResponse(error=ErrorDetail(code=code, message=message, details=details))
    return JSONResponse(
        status_code=status, content=jsonable_encoder(payload.model_dump(by_alias=True))
    )


async def _http_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    message = exc.detail if isinstance(exc.detail, str) else HTTPStatus(exc.status_code).phrase
    return _body(exc.status_code, message)


async def _validation_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    return _body(422, "Invalid request parameters", details=exc.errors())


async def _not_found(_: Request, exc: Exception) -> JSONResponse:
    return _body(404, str(exc))


async def _unexpected_error(_: Request, exc: Exception) -> JSONResponse:
    return _body(500, "Internal server error")


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(NotFoundError, _not_found)
    app.add_exception_handler(Exception, _unexpected_error)
