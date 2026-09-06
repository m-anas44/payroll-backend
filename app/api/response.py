from typing import TypeVar

from fastapi import Request

from app.schemas.response import BaseResponse

T = TypeVar("T")


def create_response(
    data: T | None = None,
    message: str | None = None,
    request: Request | None = None,
    success: bool = True,
) -> BaseResponse[T]:
    """Helper factory to build standardized BaseResponse[T] envelopes."""
    request_id = request.headers.get("X-Request-ID") if request else None
    return BaseResponse[T](
        success=success,
        data=data,
        message=message,
        request_id=request_id,
    )
