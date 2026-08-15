from fastapi import APIRouter, Depends

# from app.core.middleware.rate_limiter import RateLimiter


from app.router.v1.auth.auth_router import router as auth_router
from app.router.v1.admin.department_router import router as admin_department_router
from app.router.v1.admin.worker_router import router as admin_worker_router

# Initialize the primary application API router
api_router = APIRouter()

# =====================================================================
# ROUTER REGISTRATION
# =====================================================================
# dependencies=[Depends(RateLimiter())]

api_router.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])

# =====================================================================
# ADMIN ROUTES
# =====================================================================

api_router.include_router(admin_department_router, prefix="/api/admin", tags=["Admin - Departments"])
api_router.include_router(admin_worker_router, prefix="/api/admin", tags=["Admin - Workers"])