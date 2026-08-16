from typing import Optional
from fastapi import APIRouter, Depends, Query, status

from app.core.security import get_current_admin_user
from app.models.user import User
from app.schemas.v1.article import (
    ArticleCreateRequest,
    ArticleUpdateRequest,
    ArticleResponse,
    ArticleListResponse,
)
from app.services.v1.article_service import article_service

router = APIRouter(prefix="/articles")


@router.post(
    "",
    response_model=ArticleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new article",
)
async def create_article(
    payload: ArticleCreateRequest,
    current_user: User = Depends(get_current_admin_user),
):
    return await article_service.create_article(payload)


@router.get(
    "",
    response_model=ArticleListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of articles with search",
)
async def get_articles(
    search: Optional[str] = Query(None, description="Search term for article number or name"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_admin_user),
):
    return await article_service.get_articles(
        search=search,
        page=page,
        limit=limit,
    )


@router.get(
    "/{article_id}",
    response_model=ArticleResponse,
    status_code=status.HTTP_200_OK,
    summary="Get article details by ID",
)
async def get_article_by_id(
    article_id: str,
    current_user: User = Depends(get_current_admin_user),
):
    return await article_service.get_article_by_id(article_id)


@router.put(
    "/{article_id}",
    response_model=ArticleResponse,
    status_code=status.HTTP_200_OK,
    summary="Update article details",
)
async def update_article(
    article_id: str,
    payload: ArticleUpdateRequest,
    current_user: User = Depends(get_current_admin_user),
):
    return await article_service.update_article(article_id, payload)


@router.delete(
    "/{article_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete an article by ID",
)
async def delete_article(
    article_id: str,
    current_user: User = Depends(get_current_admin_user),
):
    return await article_service.delete_article(article_id)