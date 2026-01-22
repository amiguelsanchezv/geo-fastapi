import psycopg2
from ..config import settings

def get_connection():
    """Get a connection to the database using the centralized configuration"""
    try:
        return psycopg2.connect(
            host=settings.DB_HOST,
            port=settings.DB_PORT,
            dbname=settings.DB_NAME,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD
        )
    except psycopg2.Error as e:
        raise Exception(f"Error connecting to the database: {str(e)}")

def execute_query(query, params=None):
    """Execute a SELECT query that returns multiple rows"""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params or ())
            return cur.fetchall()

def execute_single_query(query, params=None):
    """Execute a SELECT query that returns a single row"""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params or ())
            return cur.fetchone()

def execute_write_query(query, params=None):
    """Execute an INSERT/UPDATE/DELETE query"""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params or ())
            conn.commit()
            return True
