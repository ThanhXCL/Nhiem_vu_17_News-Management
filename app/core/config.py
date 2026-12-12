import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "news_app")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "news_management")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
UPLOAD_DIR = (PROJECT_ROOT / os.getenv("UPLOAD_DIR", "uploads")).resolve()
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", str(5 * 1024 * 1024)))

if len(JWT_SECRET_KEY.encode()) < 32:
    raise ValueError("JWT_SECRET_KEY phải có ít nhất 32 byte; hãy tạo khóa riêng trong .env.")
if JWT_ALGORITHM not in {"HS256", "HS384", "HS512"}:
    raise ValueError("JWT_ALGORITHM phải là HS256, HS384 hoặc HS512.")
if JWT_ACCESS_TOKEN_EXPIRE_MINUTES < 1 or MAX_FILE_SIZE < 1:
    raise ValueError("Thời hạn token và dung lượng upload phải lớn hơn 0.")
