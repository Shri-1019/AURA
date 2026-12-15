
from services.database_service import DatabaseService


def test_postgres_connection():
    """Verify that AURA can connect to PostgreSQL."""

    database = DatabaseService()

    assert database.check_connection() is True
