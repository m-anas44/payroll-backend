import sys
import inspect
from contextlib import asynccontextmanager
from pymongo import AsyncMongoClient
from beanie import init_beanie, Document
from app.core.config import settings

def get_all_document_models():
    """
    Automatically finds all classes that inherit from beanie.Document 
    across all imported modules.
    """
    models = []
    # We look through all modules currently loaded in the system
    for name, obj in inspect.getmembers(sys.modules[__name__]):
        if inspect.isclass(obj) and issubclass(obj, Document) and obj is not Document:
            models.append(obj)
            
    # Alternatively, the most robust way if models are spread across files:
    return Document.__subclasses__()


@asynccontextmanager
async def init_db():
    try:
        models = Document.__subclasses__()  # Automatically get all Document subclasses
        print(f"Initializing Beanie with models: {[model.__name__ for model in models]}")
        env = getattr(settings, "ENVIRONMENT", "dev").lower()

        db_name = (
            settings.PROD_MONGODB_NAME if env == "prod" else settings.DEV_MONGODB_NAME
        )

        print(f"--- 🌍 Environment: {env.upper()} | DB: {db_name} ---")
        client = AsyncMongoClient(
            settings.DB_URI,
            serverSelectionTimeoutMS=10000,  # quick fail if DB is unreachable
            connectTimeoutMS=5000,
            socketTimeoutMS=10000,
            maxPoolSize=10,
            appname=settings.APP_NAME,
        )

        # Initialize Beanie
        db = client[db_name]        
        
        await init_beanie(database=db, document_models=models)
        print("Beanie initialized with Project model")

        yield

    except Exception as e:
        print(f"Error connecting or initializing DB: {e}")
        raise

    finally:
        if client:
            print("Closing MongoDB connection")
            await client.close()