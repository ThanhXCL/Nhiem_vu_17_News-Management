from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.auth import router as auth_router
from app.api.files import router as files_router
from app.api.news import router as news_router
from app.database.connection import engine

app = FastAPI(
    title="News Management API",
    description="Backend quản lý tin tức",
    version="1.0.0",
)
app.include_router(auth_router)
app.include_router(news_router)
app.include_router(files_router)


@app.get("/")
def home():
    return {"message": "News Management API is running!", "status": "success"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/health/database")
def database_health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Không kết nối được cơ sở dữ liệu") from exc
    return {"status": "success", "database": engine.url.database}
