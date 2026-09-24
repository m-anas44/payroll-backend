from fastapi import APIRouter, Depends

from app.router.v1.admin.dashboard_router import router as admin_dashboard_router
from app.router.v1.admin.article_router import router as admin_article_router
from app.router.v1.admin.department_router import router as admin_department_router
from app.router.v1.admin.operation_router import router as admin_operation_router
from app.router.v1.admin.operator_router import router as admin_operator_router
from app.router.v1.admin.payroll_router import router as admin_payroll_router
from app.router.v1.admin.production_router import router as admin_production_router
from app.router.v1.admin.production_target_router import (
    router as admin_production_target_router,
)
from app.router.v1.admin.rate_router import router as admin_rate_router
from app.router.v1.admin.worker_router import router as admin_worker_router

# operator routes imports
from app.router.v1.operator.article_router import (
    router as operator_article_router,
)
from app.router.v1.operator.department_router import (
    router as operator_department_router,
)
from app.router.v1.operator.operation_router import (
    router as operator_operation_router,
)
from app.router.v1.operator.production_router import (
    router as operator_production_router,
)
from app.router.v1.operator.production_target_router import (
    router as operator_target_router,
)
from app.router.v1.operator.rate_router import (
    router as operator_rate_router,
)
from app.router.v1.operator.worker_router import (
    router as operator_worker_router,
)


from app.core.rate_limiter import default_api_rate_limiter
from app.router.v1.auth.auth_router import router as auth_router
from app.router.v1.settings.settings_router import router as settings_router

# Initialize the primary application API router
api_router = APIRouter()

# 1. Authentication Router (uses dedicated auth_rate_limiter on sensitive endpoints)
api_router.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])

# 2. General API Router (guarded by default_api_rate_limiter for all administrative, operator, and settings routes)
general_api_router = APIRouter(dependencies=[Depends(default_api_rate_limiter)])

# =====================================================================
# ADMIN ROUTES
# =====================================================================

general_api_router.include_router(admin_dashboard_router, prefix="/admin", tags=["Admin - Dashboard"])
general_api_router.include_router(admin_department_router, prefix="/admin", tags=["Admin - Departments"])
general_api_router.include_router(admin_worker_router, prefix="/admin", tags=["Admin - Workers"])
general_api_router.include_router(admin_article_router, prefix="/admin", tags=["Admin - Article"])
general_api_router.include_router(admin_operation_router, prefix="/admin", tags=["Admin - Operation"])
general_api_router.include_router(admin_rate_router, prefix="/admin", tags=["Admin - Piece Rate"])
general_api_router.include_router(admin_production_router, prefix="/admin", tags=["Admin - Production"])
general_api_router.include_router(admin_production_target_router, prefix="/admin", tags=["Admin - Production Targets"])
general_api_router.include_router(admin_payroll_router, prefix="/admin", tags=["Admin - Payroll"])
general_api_router.include_router(admin_operator_router, prefix="/admin", tags=["Admin - Operators"])

# =====================================================================
# OPERATOR ROUTES
# =====================================================================

general_api_router.include_router(operator_production_router, prefix="/operator", tags=["Operator - Production"])
general_api_router.include_router(operator_article_router, prefix="/operator", tags=["Operator - Article"])
general_api_router.include_router(operator_department_router, prefix="/operator", tags=["Operator - Departments"])
general_api_router.include_router(operator_operation_router, prefix="/operator", tags=["Operator - Operations"])
general_api_router.include_router(operator_target_router, prefix="/operator", tags=["Operator - Production Targets"])
general_api_router.include_router(operator_worker_router, prefix="/operator", tags=["Operator - Workers"])
general_api_router.include_router(operator_rate_router, prefix="/operator", tags=["Operator - Rates"])

# =====================================================================
# SETTINGS ROUTES (Admin & Operator)
# =====================================================================
general_api_router.include_router(settings_router, prefix="/settings", tags=["Settings"])

api_router.include_router(general_api_router, prefix="/api")

