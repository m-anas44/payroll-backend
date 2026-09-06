from datetime import datetime

from pydantic import ConfigDict, Field

from app.schemas.base import CamelModel
from app.schemas.index import Status


class ArticleCreateRequest(CamelModel):
    article_number: str = Field(..., alias="articleNumber", min_length=1, max_length=100)
    name: str | None = Field(default=None, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    status: Status | None = Field(default=Status.ACTIVE)


class ArticleUpdateRequest(CamelModel):
    article_number: str | None = Field(default=None, alias="articleNumber", min_length=1, max_length=100)
    name: str | None = Field(default=None, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    status: Status | None = Field(default=None)


class ArticleResponse(CamelModel):
    id: str = Field(..., alias="_id")
    article_number: str = Field(..., alias="articleNumber")
    name: str | None = None
    description: str | None = None
    status: Status
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class ArticleListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[ArticleResponse]