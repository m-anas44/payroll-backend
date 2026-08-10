from typing import Optional
from beanie import PydanticObjectId

from app.models.user import User
from app.schemas.index import UserRole

class AuthRepository:

    async def get_user_by_email(self, email: str, role: UserRole) -> Optional[User]:
        return await User.find_one(User.email == email.lower(), User.role == role)

    async def get_user_by_id(self, user_id: PydanticObjectId) -> Optional[User]:
        return await User.get(user_id)

    async def create_user(self, user: User) -> User:
        return await user.insert()


auth_repository = AuthRepository()