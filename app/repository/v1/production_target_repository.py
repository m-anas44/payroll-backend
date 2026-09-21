from app.models.production_target import ArticleMonthlyTarget
from beanie import PydanticObjectId


class ProductionTargetRepository:

    async def create_target(self, target: ArticleMonthlyTarget) -> ArticleMonthlyTarget:
        return await target.insert()

    async def get_target_by_identifier(self, identifier: str) -> ArticleMonthlyTarget | None:
        target = await ArticleMonthlyTarget.find_one(
            ArticleMonthlyTarget.target_public_id == identifier
        )
        if not target and PydanticObjectId.is_valid(identifier):
            target = await ArticleMonthlyTarget.get(PydanticObjectId(identifier))
        return target

    async def get_target_by_article_and_month(
        self, article_id: PydanticObjectId, year: int, month: int
    ) -> ArticleMonthlyTarget | None:
        return await ArticleMonthlyTarget.find_one(
            ArticleMonthlyTarget.article_id == article_id,
            ArticleMonthlyTarget.year == year,
            ArticleMonthlyTarget.month == month,
        )

    async def get_targets(
        self,
        article_id: PydanticObjectId | None = None,
        year: int | None = None,
        month: int | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[ArticleMonthlyTarget]:
        conditions = []
        if article_id:
            conditions.append(ArticleMonthlyTarget.article_id == article_id)
        if year:
            conditions.append(ArticleMonthlyTarget.year == year)
        if month:
            conditions.append(ArticleMonthlyTarget.month == month)

        query = ArticleMonthlyTarget.find(*conditions) if conditions else ArticleMonthlyTarget.find_all()
        return await query.skip(skip).limit(limit).sort("-year", "-month").to_list()

    async def count_targets(
        self,
        article_id: PydanticObjectId | None = None,
        year: int | None = None,
        month: int | None = None,
    ) -> int:
        conditions = []
        if article_id:
            conditions.append(ArticleMonthlyTarget.article_id == article_id)
        if year:
            conditions.append(ArticleMonthlyTarget.year == year)
        if month:
            conditions.append(ArticleMonthlyTarget.month == month)

        query = ArticleMonthlyTarget.find(*conditions) if conditions else ArticleMonthlyTarget.find_all()
        return await query.count()

    async def update_target(self, target: ArticleMonthlyTarget) -> ArticleMonthlyTarget:
        return await target.save()

    async def delete_target(self, target: ArticleMonthlyTarget) -> None:
        await target.delete()


production_target_repository = ProductionTargetRepository()
