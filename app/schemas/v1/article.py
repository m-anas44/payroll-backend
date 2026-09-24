from datetime import datetime

from pydantic import ConfigDict, Field, computed_field

from app.schemas.base import CamelModel
from app.schemas.index import Status


class ArticleCreateRequest(CamelModel):
    article_number: str = Field(..., alias="articleNumber", min_length=1, max_length=100)
    name: str | None = Field(default=None, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    status: Status | None = Status.ACTIVE


class ArticleUpdateRequest(CamelModel):
    article_number: str | None = Field(default=None, alias="articleNumber", min_length=1, max_length=100)
    name: str | None = Field(default=None, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    status: Status | None = None


class ArticleResponse(CamelModel):
    article_public_id: str
    article_number: str
    name: str | None = None
    description: str | None = None
    status: Status
    total_operations: int = 0
    total_workers: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class ArticleListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[ArticleResponse]