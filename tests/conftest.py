import pytest
import psycopg

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


@pytest.fixture(scope="session")
def conn():
    try:
        c = psycopg.connect(connect_timeout=3)
    except psycopg.OperationalError as e:
        pytest.skip(f"PostgreSQL is not available: {e}")
    c.read_only = True
    yield c
    c.close()


@pytest.fixture
def rows(conn):
    def run(sql):
        with conn.cursor() as cur:
            cur.execute(sql)
            result = cur.fetchall()
        conn.rollback()
        return result

    return run