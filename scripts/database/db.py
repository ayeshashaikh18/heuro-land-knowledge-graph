import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from scripts.common import PROJECT_ROOT

load_dotenv(PROJECT_ROOT / ".env")


def get_engine(database=None):
    url = URL.create(
        "postgresql+psycopg",
        username=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=database or os.getenv("DB_NAME", "heuro_land"),
    )
    return create_engine(url)
