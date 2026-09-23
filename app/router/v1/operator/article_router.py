from fastapi import APIRouter, Query, Request, status

from app.api.response import create_response
from app.core.security import CurrentOperatorUser
from app.schemas.response import BaseResponse
from app.schemas.v1.article import (
    ArticleListResponse,
    ArticleResponse,
)
from app.services.v1.admin.article_service import article_service

router = APIRouter(prefix="/articles")


@router.get(
    "",
    response_model=BaseResponse[ArticleListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get paginated list of articles with search",
)
async def get_articles(
    request: Request,
    current_user: CurrentOperatorUser,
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
    summary="Get article details by public ID",
)
async def get_article_by_id(
    request: Request,
    article_id: str,
    current_user: CurrentOperatorUser,
) -> BaseResponse[ArticleResponse]:
    result = await article_service.get_article_by_id(article_id)
    return create_response(
        data=result, message="Article retrieved successfully", request=request
    )