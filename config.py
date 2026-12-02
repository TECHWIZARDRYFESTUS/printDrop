import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///printdrop.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", 25 * 1024 * 1024))
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "instance" / "uploads"))
    SHOP_NAME = os.getenv("SHOP_NAME", "PrintDrop Stationery Hub")
    SHOP_CODE = os.getenv("SHOP_CODE", "PRINTDROP")
    CURRENCY = os.getenv("CURRENCY", "ZMW")
    PRICE_BW_PER_PAGE = float(os.getenv("PRICE_BW_PER_PAGE", "2.50"))
    PRICE_COLOR_PER_PAGE = float(os.getenv("PRICE_COLOR_PER_PAGE", "5.00"))
    DOUBLE_SIDED_DISCOUNT = float(os.getenv("DOUBLE_SIDED_DISCOUNT", "0.00"))
    PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL", "http://127.0.0.1:5000")
    PAYMENT_MODE = os.getenv("PAYMENT_MODE", "manual")


database_url = os.getenv(
    "DATABASE_URL",
    "sqlite:///printdrop.db"
)

if database_url.startswith("postgres://"):
    database_url = database_url.replace(
        "postgres://",
        "postgresql+psycopg://",
        1
    )
elif database_url.startswith("postgresql://"):
    database_url = database_url.replace(
        "postgresql://",
        "postgresql+psycopg://",
        1
    )

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = database_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
