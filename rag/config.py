"""Configuration settings for the RAG pipeline."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
ARTICLES_DIR = DATA_DIR / "downloaded_articles_html"

# Database configuration
DATABASE_CONFIG = {
    "host": os.getenv("PGVECTOR_HOST", "localhost"),
    "port": int(os.getenv("PGVECTOR_PORT", "5433")),
    "database": os.getenv("PGVECTOR_DATABASE", "postgres"),
    "user": os.getenv("PGVECTOR_USER", "postgres"),
    "password": os.getenv("PGVECTOR_PASSWORD", "postgres"),
}

# OpenAI configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSIONS = 1536
CHAT_MODEL = "gpt-4o-mini"

# Document processing
MAX_TOKENS_PER_CHUNK = 512

# Vector search
TOP_K_RESULTS = 5
SIMILARITY_THRESHOLD = 0.3

