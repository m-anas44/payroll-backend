import logging
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import init_db
from app.router import api_router

logger = logging.getLogger("main_app")

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with init_db():
        yield

app: FastAPI = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


app.include_router(api_router)

@app.get("/")
def main():
    return {
        "message": "Welcome to the Payroll API Service. Refer to /docs for API Documentation.",
        "status": status.HTTP_200_OK
    }