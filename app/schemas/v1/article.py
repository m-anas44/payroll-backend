from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict

from app.schemas.index import Status


class ArticleCreateRequest(BaseModel):
    article_number: str = Field(..., alias="articleNumber", min_length=1, max_length=100)
    name: Optional[str] = Field(default=None, max_length=150)
    description: Optional[str] = Field(default=None, max_length=500)
    status: Optional[Status] = Field(default=Status.ACTIVE)

    model_config = ConfigDict(populate_by_name=True)


class ArticleUpdateRequest(BaseModel):
    article_number: Optional[str] = Field(default=None, alias="articleNumber", min_length=1, max_length=100)
    name: Optional[str] = Field(default=None, max_length=150)
    description: Optional[str] = Field(default=None, max_length=500)
    status: Optional[Status] = Field(default=None)

    model_config = ConfigDict(populate_by_name=True)


class ArticleResponse(BaseModel):
    id: str = Field(..., alias="_id")
    article_number: str = Field(..., alias="articleNumber")
    name: Optional[str] = None
    description: Optional[str] = None
    status: Status
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class ArticleListResponse(BaseModel):
    total: int
    page: int
    limit: int
    items: List[ArticleResponse]