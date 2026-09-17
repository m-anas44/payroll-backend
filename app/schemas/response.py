from typing import Generic, TypeVar

from app.schemas.base import CamelModel

T = TypeVar("T")


class BaseResponse(CamelModel, Generic[T]):
    """Universal response envelope matching the style guide standard."""

    success: bool = True
    data: T | None = None
    message: str | None = None
    request_id: str | None = None
