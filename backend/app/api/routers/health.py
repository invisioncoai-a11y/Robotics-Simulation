from fastapi import APIRouter
from app.persistence.database import check_database_connection
from app.configuration import settings

router = APIRouter(tags=["Health"])


@router.get("/health")
def get_health():
    db_ok = check_database_connection()
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "disconnected",
        "service": "Robot Navigation Lab API",
        "version": "1.0.0",
        "environment": settings.environment,
    }

