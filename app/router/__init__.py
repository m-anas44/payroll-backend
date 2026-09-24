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


from app.router.v1.auth.auth_router import router as auth_router
from app.router.v1.settings.settings_router import router as settings_router

# Initialize the primary application API router
api_router = APIRouter()

# =====================================================================
# ROUTER REGISTRATION
# =====================================================================

api_router.include_router(auth_router, prefix="/api/auth", tags=["Authentication"])

# =====================================================================
# ADMIN ROUTES
# =====================================================================

api_router.include_router(admin_dashboard_router, prefix="/api/admin", tags=["Admin - Dashboard"])
api_router.include_router(admin_department_router, prefix="/api/admin", tags=["Admin - Departments"])
api_router.include_router(admin_worker_router, prefix="/api/admin", tags=["Admin - Workers"])
api_router.include_router(admin_article_router, prefix="/api/admin", tags=["Admin - Article"])
api_router.include_router(admin_operation_router, prefix="/api/admin", tags=["Admin - Operation"])
api_router.include_router(admin_rate_router, prefix="/api/admin", tags=["Admin - Piece Rate"])
api_router.include_router(admin_production_router, prefix="/api/admin", tags=["Admin - Production"])
api_router.include_router(admin_production_target_router, prefix="/api/admin", tags=["Admin - Production Targets"])
api_router.include_router(admin_payroll_router, prefix="/api/admin", tags=["Admin - Payroll"])
api_router.include_router(admin_operator_router, prefix="/api/admin", tags=["Admin - Operators"])

# =====================================================================
# OPERATOR ROUTES
# =====================================================================

api_router.include_router(operator_production_router, prefix="/api/operator", tags=["Operator - Production"])
api_router.include_router(operator_article_router, prefix="/api/operator", tags=["Operator - Article"])
api_router.include_router(operator_department_router, prefix="/api/operator", tags=["Operator - Departments"])
api_router.include_router(operator_operation_router, prefix="/api/operator", tags=["Operator - Operations"])
api_router.include_router(operator_target_router, prefix="/api/operator", tags=["Operator - Production Targets"])
api_router.include_router(operator_worker_router, prefix="/api/operator", tags=["Operator - Workers"])
api_router.include_router(operator_rate_router, prefix="/api/operator", tags=["Operator - Rates"])

# =====================================================================
# SETTINGS ROUTES (Admin & Operator)
# =====================================================================
api_router.include_router(settings_router, prefix="/api/settings", tags=["Settings"])

