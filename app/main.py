import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.core.config import settings
from app.core.database import init_db
from app.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with init_db():
        yield


app: FastAPI = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    start_time = time.perf_counter()

    try:
        response = await call_next(request)
        latency = (time.perf_counter() - start_time) * 1000

        logger.info(
            f"ID: {request_id} | METHOD: {request.method} | "
            f"PATH: {request.url.path} | STATUS: {response.status_code} | "
            f"LATENCY: {latency:.2f}ms"
        )

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = f"{latency:.2f}ms"
        return response

    except Exception as e:
        logger.error(f"ID: {request_id} | CRITICAL ERROR: {str(e)}")
        raise


app.include_router(api_router)


@app.get("/")
def main():
    return {
        "message": "Welcome to the Payroll API Service. Refer to /docs for API Documentation.",
        "status": status.HTTP_200_OK,
    }