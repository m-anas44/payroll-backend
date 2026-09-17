from beanie import PydanticObjectId
from beanie.odm.queries.find import FindMany
from beanie.operators import Or, RegEx

from app.models.article import Article


class ArticleRepository:

    async def create_article(self, article: Article) -> Article:
        return await article.insert()

    async def get_article_by_public_id(self, public_id: str) -> Article | None:
        return await Article.find_one(Article.article_public_id == public_id)

    async def get_article_by_identifier(self, identifier: str) -> Article | None:
        """Finds an article by articlePublicId or MongoDB ObjectId."""
        article = await Article.find_one(Article.article_public_id == identifier)
        if not article and PydanticObjectId.is_valid(identifier):
            article = await Article.get(PydanticObjectId(identifier))
        return article

    async def get_article_by_number(self, article_number: str) -> Article | None:
        return await Article.find_one(Article.article_number == article_number)

    async def get_articles(
        self,
        search: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Article]:
        query = self._build_search_query(search=search)
        return await query.skip(skip).limit(limit).sort("-createdAt").to_list()

    async def count_articles(
        self,
        search: str | None = None,
    ) -> int:
        query = self._build_search_query(search=search)
        return await query.count()

    async def update_article(self, article: Article) -> Article:
        return await article.save()

    async def delete_article(self, article: Article) -> None:
        await article.delete()

    def _build_search_query(
        self,
        search: str | None = None,
    ) -> FindMany[Article]:
        if search and search.strip():
            s = search.strip()
            return Article.find(
                Or(
                    RegEx(Article.article_number, s, "i"),
                    RegEx(Article.name, s, "i"),
                    RegEx(Article.article_public_id, s, "i"),
                )
            )
        return Article.find_all()


article_repository = ArticleRepository()