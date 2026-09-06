import importlib
import pkgutil
from contextlib import asynccontextmanager

from beanie import Document, init_beanie
from loguru import logger
from pymongo import AsyncMongoClient

import app.models
from app.core.config import settings
from app.models.base import Base


def get_all_document_models() -> list[type[Document]]:
    """
    1. Dynamically imports all files in app/models/ package so Python loads them.
    2. Recursively collects all subclasses of beanie.Document, excluding abstract base models.
    """
    package = app.models
    for _, module_name, _ in pkgutil.walk_packages(package.__path__, package.__name__ + "."):
        importlib.import_module(module_name)

    def get_subclasses(cls):
        subclasses = set()
        for subclass in cls.__subclasses__():
            subclasses.add(subclass)
            subclasses.update(get_subclasses(subclass))
        return subclasses

    all_models = [
        model for model in get_subclasses(Document)
        if model is not Base
    ]

    return all_models


async def seed_initial_admin() -> None:
    """
    Checks if an ADMIN user exists. If not, seeds the initial ADMIN account
    using environment settings.
    """
    from app.core.security import hash_password
    from app.models.user import User
    from app.schemas.index import Status, UserRole

    admin_exists = await User.find_one(User.role == UserRole.ADMIN)
    if not admin_exists:
        logger.info(f"No ADMIN user found. Seeding initial admin: {settings.FIRST_ADMIN_EMAIL}")
        admin_user = User(
            name=getattr(settings, "FIRST_ADMIN_NAME", "System Admin"),
            email=settings.FIRST_ADMIN_EMAIL.lower(),
            password_hash=hash_password(settings.FIRST_ADMIN_PASSWORD),
            role=UserRole.ADMIN,
            status=Status.ACTIVE,
        )
        await admin_user.insert()
        logger.info("Initial ADMIN user seeded successfully!")


@asynccontextmanager
async def init_db():
    client: AsyncMongoClient | None = None
    try:
        models = get_all_document_models()
        logger.info(f"Initializing Beanie with models: {[model.__name__ for model in models]}")

        env = getattr(settings, "ENVIRONMENT", "dev").lower()
        db_name = (
            settings.PROD_MONGODB_NAME if env == "prod" else settings.DEV_MONGODB_NAME
        )

        logger.info(f"Environment: {env.upper()} | DB: {db_name}")
        client = AsyncMongoClient(
            settings.DB_URI,
            serverSelectionTimeoutMS=10000,
            connectTimeoutMS=5000,
            socketTimeoutMS=10000,
            maxPoolSize=10,
            appname=settings.APP_NAME,
        )

        db = client[db_name]

        await init_beanie(database=db, document_models=models)
        logger.info("Beanie initialized successfully!")

        await seed_initial_admin()

        yield

    except Exception as e:
        logger.error(f"Error connecting or initializing DB: {e}")
        raise

    finally:
        if client:
            logger.info("Closing MongoDB connection")
            await client.close()