"""
Configuration management for AskDocs application.
"""
import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).parent

# Environment
ENV = os.environ.get("FLASK_ENV", "development")
DEBUG = ENV == "development"

# Ollama Configuration
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434/api/generate")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3:8b")
OLLAMA_TIMEOUT = int(os.environ.get("OLLAMA_TIMEOUT", "300"))

# Database Configuration
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{BASE_DIR / 'askdocs.db'}")

# Vector Store Configuration
VECTOR_DB_PATH = os.environ.get("VECTOR_DB_PATH", str(BASE_DIR / "chroma_db"))
EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

# Scraping Configuration
MAX_PAGES_PER_SITE = int(os.environ.get("MAX_PAGES_PER_SITE", "50"))
SCRAPING_TIMEOUT = int(os.environ.get("SCRAPING_TIMEOUT", "30"))
MAX_WORKERS = int(os.environ.get("MAX_WORKERS", "5"))

# Chunking Configuration
CHUNK_SIZE = int(os.environ.get("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.environ.get("CHUNK_OVERLAP", "200"))

# Retrieval Configuration
TOP_K_RESULTS = int(os.environ.get("TOP_K_RESULTS", "5"))
MIN_SIMILARITY_SCORE = float(os.environ.get("MIN_SIMILARITY_SCORE", "0.3"))

# Rate Limiting
RATE_LIMIT_ENABLED = os.environ.get("RATE_LIMIT_ENABLED", "true").lower() == "true"
RATE_LIMIT_SCRAPE = os.environ.get("RATE_LIMIT_SCRAPE", "5 per hour")
RATE_LIMIT_CHAT = os.environ.get("RATE_LIMIT_CHAT", "30 per minute")

# Security
ALLOWED_DOMAINS = os.environ.get("ALLOWED_DOMAINS", "").split(",") if os.environ.get("ALLOWED_DOMAINS") else []
MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH", "16777216"))  # 16MB

# Logging
LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# Session Configuration
SESSION_TIMEOUT_MINUTES = int(os.environ.get("SESSION_TIMEOUT_MINUTES", "60"))
