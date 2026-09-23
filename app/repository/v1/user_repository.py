from beanie import PydanticObjectId
from beanie.operators import In

from app.models.user import User
from app.schemas.index import UserRole


class UserRepository:

    async def create_user(self, user: User) -> User:
        return await user.insert()

    async def get_user_by_id(self, user_id: PydanticObjectId) -> User | None:
        return await User.get(user_id)

    async def get_user_by_identifier(self, identifier: str) -> User | None:
        """Finds user by userPublicId or fallback MongoDB ObjectId."""
        user = await User.find_one(User.user_public_id == identifier)
        if not user and PydanticObjectId.is_valid(identifier):
            user = await User.get(PydanticObjectId(identifier))
        return user

    async def get_users_by_ids(self, ids: list[PydanticObjectId]) -> list[User]:
        if not ids:
            return []
        return await User.find(In(User.id, ids)).to_list()

    async def get_user_by_email(self, email: str) -> User | None:
        return await User.find_one(User.email == email.lower())

    async def get_operators(
        self,
        skip: int = 0,
        limit: int = 20,
    ) -> list[User]:
        return await User.find(
            User.role == UserRole.OPERATOR
        ).skip(skip).limit(limit).sort("-createdAt").to_list()

    async def count_operators(self) -> int:
        return await User.find(User.role == UserRole.OPERATOR).count()

    async def update_user(self, user: User) -> User:
        return await user.save()

    async def delete_user(self, user: User) -> None:
        await user.delete()


user_repository = UserRepository()