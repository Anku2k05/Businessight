
from fastapi import FastAPI

from app.database.connection import test_connection

app = FastAPI(
    title="InsightFlow AI",
    description="Automated Data Engineering and BI Platform",
    version="1.0.0"
)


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
