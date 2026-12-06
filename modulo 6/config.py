"""Configuración del proyecto: lee variables desde .env."""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-key-insegura")
    KEYDB_HOST = os.getenv("KEYDB_HOST", "localhost")
    KEYDB_PORT = int(os.getenv("KEYDB_PORT", 6379))
    KEYDB_DB = int(os.getenv("KEYDB_DB", 0))
    KEYDB_PASSWORD = os.getenv("KEYDB_PASSWORD") or None
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"
