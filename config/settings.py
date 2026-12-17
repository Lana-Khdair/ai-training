from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _path(name: str, default: str) -> Path:
    p = Path(os.getenv(name, default))
    return p if p.is_absolute() else BASE_DIR / p


# ---------- paths ----------
DATA_DIR = _path("DATA_DIR", "data")
RAW_DIR = DATA_DIR / "raw"
CLEAN_DIR = DATA_DIR / "clean"
FEATURES_DIR = DATA_DIR / "features"
LOG_DIR = DATA_DIR / "logs"
DB_PATH = _path("DB_PATH", "data/menu.db")

# ---------- scraper ----------
BASE_URL = os.getenv("BASE_URL", "https://foodnevercome.com")
ORDER_URL = f"{BASE_URL}/order"
USER_AGENT = os.getenv("USER_AGENT", "FoodMenuPipeline/1.0 (student project;)")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "20"))

# ---------- pipeline (retries for the scraper stage) ----------
SCRAPE_ATTEMPTS = int(os.getenv("SCRAPE_ATTEMPTS", "3"))
SCRAPE_RETRY_WAIT = int(os.getenv("SCRAPE_RETRY_WAIT", "30"))

# ---------- data quality / safety limits ----------
MAX_REJECT_RATIO = float(os.getenv("MAX_REJECT_RATIO", "0.20"))
MAX_REMOVED_RATIO = float(os.getenv("MAX_REMOVED_RATIO", "0.30"))
MIN_ACTIVE_FOR_GUARD = int(os.getenv("MIN_ACTIVE_FOR_GUARD", "10"))
MIN_SAMPLES = int(os.getenv("MIN_SAMPLES", "1"))

# ---------- vectorstore / vector store ----------
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "google/embeddinggemma-2")
EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "768"))
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "menu_items")
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

# ---------- LLM ----------
GROQ_API_KEY = os.getenv("GROQ_API_KEY")


# Parsing LLM
GROQ_MODEL = os.getenv("GROQ_MODEL")
PARSING_TEMPERATURE = float(os.getenv("PARSING_TEMPERATURE", "0"))
PARSING_REASONING_EFFORT = os.getenv("PARSING_REASONING_EFFORT", "medium")

# Generation LLM
GROQ_GENERATION_MODEL = os.getenv("GROQ_GENERATION_MODEL")
GENERATION_TEMPERATURE = float(os.getenv("GENERATION_TEMPERATURE", "0"))
GENERATION_REASONING_EFFORT = os.getenv("GENERATION_REASONING_EFFORT", "low")

APP_BASE_URL = os.getenv(
    "APP_BASE_URL",
    "http://127.0.0.1:8000"
)

# Authentication settings

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

JWT_ALGORITHM = os.getenv(
    "JWT_ALGORITHM", "HS256"
)

CUSTOMER_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("CUSTOMER_TOKEN_EXPIRE_MINUTES", "180")
)

ADMIN_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ADMIN_TOKEN_EXPIRE_MINUTES", "480")
)
DEMO_PHONE_LOGIN = (
    os.getenv("DEMO_PHONE_LOGIN", "false").lower() == "true"
)