from contextlib import contextmanager
import os
import psycopg
from psycopg.rows import dict_row


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if url:
        return url

    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    name = os.getenv("DB_NAME", "wiremit")
    user = os.getenv("DB_USER", "wiremit")
    password = os.getenv("DB_PASSWORD", "wiremit")
    return f"postgresql://{user}:{password}@{host}:{port}/{name}"


@contextmanager
def get_connection():
    conn = psycopg.connect(get_database_url(), row_factory=dict_row)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()