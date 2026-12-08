
from fastapi import FastAPI

app = FastAPI(
    title="InsightFlow AI",
    description="Automated Data Engineering and Business Intelligence Platform",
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
gi