from beanie import PydanticObjectId

from app.models.user import User
from app.schemas.index import UserRole


class AuthRepository:

    async def get_user_by_email(self, email: str, role: UserRole) -> User | None:
        """Finds user by lowercase email and matching role enum without raw string lower() call."""
        return await User.find_one(
            User.email == email.strip().lower(),
            User.role == role,
        )

    async def get_user_by_id(self, user_id: PydanticObjectId) -> User | None:
        return await User.get(user_id)

    async def create_user(self, user: User) -> User:
        return await user.insert()

    async def update_user(self, user: User) -> User:
        return await user.save()


auth_repository = AuthRepository()