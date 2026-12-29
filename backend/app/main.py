
from fastapi import FastAPI

from app.api.auth import router as auth_router
from app.api.organization import router as organization_router
from fastapi.middleware.cors import CORSMiddleware
from app.database.connection import test_connection
from app.api.datasets import router as datasets_router
from app.api.analytics import router as analytics_router
from app.api.dashboards import router as dashboards_router
from app.api.business_insights import router as business_insights_router
app = FastAPI(
    title="InsightFlow AI",
    description="Automated Data Engineering and BI Platform",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth_router)
app.include_router(organization_router)
app.include_router(datasets_router)
app.include_router(analytics_router)
app.include_router(dashboards_router)
app.include_router(business_insights_router)
@app.get("/")
def home():
    return {
        "message": "Welcome to InsightFlow AI",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "InsightFlow API"
    }


@app.get("/health/database")
def database_health():

    result = test_connection()

    return {
        "database": "connected",
        "test_query_result": result
    }
