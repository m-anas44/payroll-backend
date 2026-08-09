from fastapi import APIRouter, Depends

# =====================================================================
# CORE MIDDLEWARE & CORE DEPENDENCIES
# =====================================================================
# from app.core.middleware.rate_limiter import RateLimiter

# =====================================================================
# STATIC ROUTES & INFRASTRUCTURE
# =====================================================================
from app.router.v1.auth.auth_router import router as auth_router


# Initialize the primary application API router
api_router = APIRouter()

# =====================================================================
# ROUTER REGISTRATION
# =====================================================================
# dependencies=[Depends(RateLimiter())]

api_router.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])
