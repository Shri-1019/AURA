
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv


class DatabaseServiceError(Exception):
    """Represents a failure in the PostgreSQL database service."""


class DatabaseService:
    """Manages connections between AURA and PostgreSQL."""

    def __init__(self):
        # Load the .env file from the backend directory.
        env_path = Path(__file__).resolve().parent.parent / ".env"
        load_dotenv(dotenv_path=env_path)

        # Read database configuration.
        self.host = os.getenv("DB_HOST")
        self.database = os.getenv("DB_NAME")
        self.user = os.getenv("DB_USER")
        self.password = os.getenv("DB_PASSWORD")

        try:
            self.port = int(os.getenv("DB_PORT", "5432"))
        except ValueError as error:
            raise DatabaseServiceError(
                "DB_PORT must be a valid number."
            ) from error

        # Validate required configuration.
        required_settings = {
            "DB_HOST": self.host,
            "DB_NAME": self.database,
            "DB_USER": self.user,
            "DB_PASSWORD": self.password,
        }

        missing_settings = [
            name for name, value in required_settings.items()
            if not value
        ]

        if missing_settings:
            raise DatabaseServiceError(
                "Missing database configuration: "
                + ", ".join(missing_settings)
            )

    def get_connection(self) -> psycopg.Connection:
        """Create and return a PostgreSQL connection."""

        try:
            connection = psycopg.connect(
                host=self.host,
                port=self.port,
                dbname=self.database,
                user=self.user,
                password=self.password,
                connect_timeout=5
            )

            return connection

        except psycopg.Error as error:
            raise DatabaseServiceError(
                "Could not connect to the AURA PostgreSQL database."
            ) from error

    def check_connection(self) -> bool:
        """Check whether AURA can communicate with PostgreSQL."""

        connection = self.get_connection()

        try:
            connection.execute("SELECT 1;")
            return True

        except psycopg.Error as error:
            raise DatabaseServiceError(
                "PostgreSQL connection test failed."
            ) from error

        finally:
            connection.close()
