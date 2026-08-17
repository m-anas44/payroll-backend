from typing import Optional, List
from beanie import PydanticObjectId
from beanie.operators import RegEx, Or, In
from beanie.odm.queries.find import FindMany

from app.models.article import Article


class ArticleRepository:

    async def create_article(self, article: Article) -> Article:
        return await article.insert()

    async def get_article_by_id(self, article_id: PydanticObjectId) -> Optional[Article]:
        return await Article.get(article_id)

    async def get_articles_by_ids(self, ids: List[PydanticObjectId]) -> List[Article]:
        if not ids:
            return []
        return await Article.find(In(Article.id, ids)).to_list()

    async def get_article_by_number(self, article_number: str) -> Optional[Article]:
        return await Article.find_one(Article.article_number == article_number)

    async def get_articles(
        self,
        search: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> List[Article]:
        query = self._build_search_query(search=search)
        return await query.skip(skip).limit(limit).sort("-createdAt").to_list()

    async def count_articles(
        self,
        search: Optional[str] = None,
    ) -> int:
        query = self._build_search_query(search=search)
        return await query.count()

    async def update_article(self, article: Article) -> Article:
        return await article.save()

    async def delete_article(self, article: Article) -> None:
        await article.delete()

    def _build_search_query(
        self,
        search: Optional[str] = None,
    ) -> FindMany[Article]:
        if search and search.strip():
            s = search.strip()
            return Article.find(
                Or(
                    RegEx(Article.article_number, s, "i"),
                    RegEx(Article.name, s, "i"),
                )
            )
        return Article.find_all()


article_repository = ArticleRepository()