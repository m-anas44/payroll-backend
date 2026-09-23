import base64
import importlib
import pkgutil
from contextlib import asynccontextmanager

from beanie import Document, init_beanie
from loguru import logger
from pymongo import AsyncMongoClient
from pymongo.encryption_options import AutoEncryptionOpts

import app.models
from app.core.config import settings
from app.core.encryption_schemas import get_csfle_schema_map
from app.models.base import Base


def _get_kms_providers() -> dict:
    """
    Decodes the 96-byte master key stored as Base64 in Infisical / .env
    and returns the local KMS provider dictionary for PyMongo.
    """
    b64_key = getattr(settings, "MASTER_KEY_BASE64", None)
    if not b64_key:
        raise ValueError(
            "MASTER_KEY_BASE64 is missing. Store this secret in Infisical or your .env file."
        )

    try:
        master_key_bytes = base64.b64decode(b64_key)
    except Exception as exc:
        raise ValueError(f"Failed to decode MASTER_KEY_BASE64: {exc}") from exc

    if len(master_key_bytes) != 96:
        raise ValueError(
            f"Invalid master key length: Expected 96 bytes, received {len(master_key_bytes)} bytes."
        )

    return {"local": {"key": master_key_bytes}}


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

        # 1. Prepare CSFLE KMS credentials and collection schema map
        kms_providers = _get_kms_providers()
        schema_map = get_csfle_schema_map(db_name)

        # 2. Configure AutoEncryptionOpts pointing to crypt_shared
        crypt_path = settings.RESOLVED_CRYPT_SHARED_PATH
        logger.info(f"Loading Crypt Shared Library from: {crypt_path}")

        auto_encryption_opts = AutoEncryptionOpts(
            kms_providers=kms_providers,
            key_vault_namespace="encryption.__keyVault",
            schema_map=schema_map,
            crypt_shared_lib_path=crypt_path,
            crypt_shared_lib_required=True,  # Ensures the in-process library is used without spawning mongocryptd
        )

        # 3. Initialize AsyncMongoClient with CSFLE options enabled
        client = AsyncMongoClient(
            settings.DB_URI,
            serverSelectionTimeoutMS=10000,
            connectTimeoutMS=5000,
            socketTimeoutMS=10000,
            maxPoolSize=10,
            appname=settings.APP_NAME,
            auto_encryption_opts=auto_encryption_opts,
        )

        db = client[db_name]

        # 4. Initialize Beanie ODM
        await init_beanie(database=db, document_models=models)
        logger.info("Beanie initialized successfully with CSFLE transparent encryption!")

        # 5. Run startup seeding routines
        await seed_initial_admin()

        yield

    except Exception as e:
        logger.error(f"Error connecting or initializing DB: {e}")
        raise

    finally:
        if client:
            logger.info("Closing MongoDB connection")
            await client.close()