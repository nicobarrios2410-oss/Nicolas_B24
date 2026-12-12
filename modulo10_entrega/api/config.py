import os

from dotenv import load_dotenv

load_dotenv()


class Config:
    DATABASE = os.getenv("DATABASE", "books.db")
    API_KEY = os.getenv("API_KEY", "")
