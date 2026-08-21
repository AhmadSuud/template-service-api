import psycopg2
from psycopg2.extras import RealDictCursor
from config import Config
import logging

logger = logging.getLogger(__name__)

def get_db_connection():
    """Membuat koneksi baru ke database setiap kali dipanggil oleh endpoint."""
    try:
        conn = psycopg2.connect(
            Config.get_db_connection_string(),
            cursor_factory=RealDictCursor
        )
        return conn
    except Exception as e:
        logger.error(f"Gagal koneksi ke database: {e}")
        raise e