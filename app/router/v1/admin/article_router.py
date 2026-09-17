from fastapi import APIRouter, Query, Request, status

from app.api.response import create_response
from app.core.security import CurrentAdminUser
from app.schemas.response import BaseResponse
from app.schemas.v1.article import (
    ArticleCreateRequest,
    ArticleListResponse,
    ArticleResponse,
    ArticleUpdateRequest,
)
from app.services.v1.admin.article_service import article_service

router = APIRouter(prefix="/articles", tags=["Articles"])


@router.post(
    "",
    response_model=BaseResponse[ArticleResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new article",
)
async def create_article(
    request: Request,
    payload: ArticleCreateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[ArticleResponse]:
    result = await article_service.create_article(payload)
    return create_response(
        data=result, message="Article created successfully", request=request
    )


@router.get(
    "",
    response_model=BaseResponse[ArticleListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of articles with search",
)
async def get_articles(
    request: Request,
    current_user: CurrentAdminUser,
    search: str | None = Query(
        None, description="Search by article number, public ID, or name"
    ),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
) -> BaseResponse[ArticleListResponse]:
    result = await article_service.get_articles(
        search=search,
        page=page,
        limit=limit,
    )
    return create_response(
        data=result, message="Articles retrieved successfully", request=request
    )


@router.get(
    "/{article_id}",
    response_model=BaseResponse[ArticleResponse],
    status_code=status.HTTP_200_OK,
    summary="Get article details with routing and piece rates by public ID",
)
async def get_article_by_id(
    request: Request,
    article_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[ArticleResponse]:
    result = await article_service.get_article_by_id(article_id)
    return create_response(
        data=result, message="Article retrieved successfully", request=request
    )


@router.put(
    "/{article_id}",
    response_model=BaseResponse[ArticleResponse],
    status_code=status.HTTP_200_OK,
    summary="Update article details and routing by public ID",
)
async def update_article(
    request: Request,
    article_id: str,
    payload: ArticleUpdateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[ArticleResponse]:
    result = await article_service.update_article(article_id, payload)
    return create_response(
        data=result, message="Article updated successfully", request=request
    )


@router.delete(
    "/{article_id}",
    response_model=BaseResponse[dict[str, str]],
    status_code=status.HTTP_200_OK,
    summary="Delete an article by public ID",
)
async def delete_article(
    request: Request,
    article_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[dict[str, str]]:
    result = await article_service.delete_article(article_id)
    return create_response(
        data=result, message="Article deleted successfully", request=request
    )
