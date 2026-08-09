import importlib
import pkgutil
import sys
from contextlib import asynccontextmanager
from pymongo import AsyncMongoClient
from beanie import init_beanie, Document
import app.models  # Package containing your models
from app.core.config import settings
from app.models.base import Base


def get_all_document_models():
    """
    1. Dynamically imports all files in app/models/ package so Python loads them.
    2. Recursively collects all subclasses of beanie.Document, excluding abstract base models.
    """
    # Step 1: Import all modules in the app.models directory
    package = app.models
    for _, module_name, _ in pkgutil.walk_packages(package.__path__, package.__name__ + "."):
        importlib.import_module(module_name)

    # Step 2: Helper function to recursively find all subclasses
    def get_subclasses(cls):
        subclasses = set()
        for subclass in cls.__subclasses__():
            subclasses.add(subclass)
            subclasses.update(get_subclasses(subclass))
        return subclasses

    # Step 3: Get all subclasses and exclude 'Base' (which is just an abstract base)
    all_models = [
        model for model in get_subclasses(Document) 
        if model is not Base
    ]

    return all_models


@asynccontextmanager
async def init_db():
    try:
        models = get_all_document_models()
        print(f"Initializing Beanie with models: {[model.__name__ for model in models]}")

        env = getattr(settings, "ENVIRONMENT", "dev").lower()
        db_name = (
            settings.PROD_MONGODB_NAME if env == "prod" else settings.DEV_MONGODB_NAME
        )

        print(f"--- 🌍 Environment: {env.upper()} | DB: {db_name} ---")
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
        print("Beanie initialized successfully!")

        yield

    except Exception as e:
        print(f"Error connecting or initializing DB: {e}")
        raise

    finally:
        if client:
            print("Closing MongoDB connection")
            await client.close()