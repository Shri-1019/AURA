
import uuid
from pathlib import Path

import psycopg


class MemoryServiceError(Exception):
    """Represents a failure in the AURA memory service."""


class MemoryService:
    """Manages AURA conversations, messages and long-term memories."""

    DEFAULT_USER_ID = "default_user"

    def __init__(self, database_service):
        self.database = database_service

    # --------------------------------------------------
    # DATABASE INITIALIZATION
    # --------------------------------------------------

    def initialize_schema(self) -> None:
        """Create the memory tables and indexes if they do not exist."""

        schema_path = Path(__file__).resolve().parent / "schema.sql"

        try:
            schema_sql = schema_path.read_text(encoding="utf-8")

            with self.database.get_connection() as connection:
                connection.execute(schema_sql, prepare=False)

        except (OSError, psycopg.Error) as error:
            raise MemoryServiceError(
                "Failed to initialize the memory database schema."
            ) from error

    # --------------------------------------------------
    # CONVERSATIONS
    # --------------------------------------------------

    def create_conversation(
        self,
        user_id: str = DEFAULT_USER_ID,
        title: str = None,
    ) -> str:
        """Create a conversation and return its UUID."""

        if not user_id or not user_id.strip():
            raise MemoryServiceError("A valid user ID is required.")

        conversation_id = uuid.uuid4()

        try:
            with self.database.get_connection() as connection:
                connection.execute(
                    """
                    INSERT INTO conversations (
                        id,
                        user_id,
                        title
                    )
                    VALUES (%s, %s, %s);
                    """,
                    (conversation_id, user_id, title),
                )

            return str(conversation_id)

        except psycopg.Error as error:
            raise MemoryServiceError(
                "Failed to create the conversation."
            ) from error

    def get_conversation(
        self,
        conversation_id: str,
        user_id: str = DEFAULT_USER_ID,
    ) -> dict | None:
        """Retrieve a conversation belonging to the specified user."""

        try:
            conversation_id = uuid.UUID(str(conversation_id))

            with self.database.get_connection() as connection:
                row = connection.execute(
                    """
                    SELECT
                        id,
                        user_id,
                        title,
                        created_at,
                        updated_at
                    FROM conversations
                    WHERE id = %s AND user_id = %s;
                    """,
                    (conversation_id, user_id),
                ).fetchone()

            if row is None:
                return None

            return {
                "id": str(row[0]),
                "user_id": row[1],
                "title": row[2],
                "created_at": row[3],
                "updated_at": row[4],
            }

        except (psycopg.Error, ValueError, TypeError) as error:
            raise MemoryServiceError(
                "Failed to retrieve the conversation."
            ) from error

    def list_conversations(
        self,
        user_id: str = DEFAULT_USER_ID,
        limit: int = 50,
    ) -> list[dict]:
        """List the most recently updated conversations."""

        if not isinstance(limit, int) or isinstance(limit, bool):
            raise MemoryServiceError("Limit must be an integer.")

        if limit < 1 or limit > 200:
            raise MemoryServiceError("Limit must be between 1 and 200.")

        try:
            with self.database.get_connection() as connection:
                rows = connection.execute(
                    """
                    SELECT
                        id,
                        user_id,
                        title,
                        created_at,
                        updated_at
                    FROM conversations
                    WHERE user_id = %s
                    ORDER BY updated_at DESC
                    LIMIT %s;
                    """,
                    (user_id, limit),
                ).fetchall()

            return [
                {
                    "id": str(row[0]),
                    "user_id": row[1],
                    "title": row[2],
                    "created_at": row[3],
                    "updated_at": row[4],
                }
                for row in rows
            ]

        except psycopg.Error as error:
            raise MemoryServiceError(
                "Failed to list conversations."
            ) from error

    # --------------------------------------------------
    # CONVERSATION MESSAGES
    # --------------------------------------------------

    def save_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        user_id: str = DEFAULT_USER_ID,
    ) -> int:
        """Save a message to an existing user's conversation."""

        if role not in ("user", "assistant", "system"):
            raise MemoryServiceError("Invalid message role.")

        if not isinstance(content, str) or not content.strip():
            raise MemoryServiceError("Message content cannot be empty.")

        try:
            conversation_id = uuid.UUID(str(conversation_id))

            with self.database.get_connection() as connection:
                with connection.cursor() as cursor:

                    # Verify conversation ownership.
                    cursor.execute(
                        """
                        SELECT id
                        FROM conversations
                        WHERE id = %s AND user_id = %s;
                        """,
                        (conversation_id, user_id),
                    )

                    if cursor.fetchone() is None:
                        raise MemoryServiceError(
                            "Conversation not found."
                        )

                    cursor.execute(
                        """
                        INSERT INTO conversation_messages (
                            conversation_id,
                            role,
                            content
                        )
                        VALUES (%s, %s, %s)
                        RETURNING id;
                        """,
                        (conversation_id, role, content),
                    )

                    message_id = cursor.fetchone()[0]

                    cursor.execute(
                        """
                        UPDATE conversations
                        SET updated_at = NOW()
                        WHERE id = %s AND user_id = %s;
                        """,
                        (conversation_id, user_id),
                    )

            return message_id

        except MemoryServiceError:
            raise

        except (psycopg.Error, ValueError, TypeError) as error:
            raise MemoryServiceError(
                "Failed to save the conversation message."
            ) from error

    def get_messages(
        self,
        conversation_id: str,
        user_id: str = DEFAULT_USER_ID,
        limit: int = 100,
    ) -> list[dict]:
        """Retrieve messages from a conversation in chronological order."""

        if not isinstance(limit, int) or isinstance(limit, bool):
            raise MemoryServiceError("Limit must be an integer.")

        if limit < 1 or limit > 1000:
            raise MemoryServiceError("Limit must be between 1 and 1000.")

        try:
            conversation_id = uuid.UUID(str(conversation_id))

            with self.database.get_connection() as connection:

                # Verify ownership before retrieving messages.
                conversation = connection.execute(
                    """
                    SELECT id
                    FROM conversations
                    WHERE id = %s AND user_id = %s;
                    """,
                    (conversation_id, user_id),
                ).fetchone()

                if conversation is None:
                    return []

                rows = connection.execute(
                    """
                    SELECT id, role, content, created_at
                    FROM conversation_messages
                    WHERE conversation_id = %s
                    ORDER BY created_at DESC, id DESC
                    LIMIT %s;
                    """,
                    (conversation_id, limit),
                ).fetchall()

            # Restore chronological order after limiting.
            rows.reverse()

            return [
                {
                    "id": row[0],
                    "role": row[1],
                    "content": row[2],
                    "created_at": row[3],
                }
                for row in rows
            ]

        except (psycopg.Error, ValueError, TypeError) as error:
            raise MemoryServiceError(
                "Failed to retrieve conversation messages."
            ) from error

    # --------------------------------------------------
    # LONG-TERM MEMORY
    # --------------------------------------------------

    def add_memory(
        self,
        memory_text: str,
        category: str = "general",
        user_id: str = DEFAULT_USER_ID,
        source_conversation_id: str = None,
        importance: int = 3,
    ) -> int:
        """Store a long-term memory."""

        if not isinstance(memory_text, str) or not memory_text.strip():
            raise MemoryServiceError("Memory content cannot be empty.")

        if not isinstance(category, str) or not category.strip():
            raise MemoryServiceError("A valid memory category is required.")

        if (
            not isinstance(importance, int)
            or isinstance(importance, bool)
            or not 1 <= importance <= 5
        ):
            raise MemoryServiceError(
                "Memory importance must be between 1 and 5."
            )

        try:
            if source_conversation_id is not None:
                source_conversation_id = uuid.UUID(
                    str(source_conversation_id)
                )

            with self.database.get_connection() as connection:

                # Verify the source conversation belongs to this user.
                if source_conversation_id is not None:
                    source = connection.execute(
                        """
                        SELECT id
                        FROM conversations
                        WHERE id = %s AND user_id = %s;
                        """,
                        (source_conversation_id, user_id),
                    ).fetchone()

                    if source is None:
                        raise MemoryServiceError(
                            "Source conversation not found."
                        )

                row = connection.execute(
                    """
                    INSERT INTO user_memories (
                        user_id,
                        memory_text,
                        category,
                        source_conversation_id,
                        importance
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id;
                    """,
                    (
                        user_id,
                        memory_text.strip(),
                        category.strip().lower(),
                        source_conversation_id,
                        importance,
                    ),
                ).fetchone()

            return row[0]

        except MemoryServiceError:
            raise

        except (psycopg.Error, ValueError, TypeError) as error:
            raise MemoryServiceError(
                "Failed to store the long-term memory."
            ) from error

    def list_memories(
        self,
        user_id: str = DEFAULT_USER_ID,
        category: str = None,
        limit: int = 100,
    ) -> list[dict]:
        """Retrieve active memories belonging to a user."""

        if not isinstance(limit, int) or isinstance(limit, bool):
            raise MemoryServiceError("Limit must be an integer.")

        if limit < 1 or limit > 500:
            raise MemoryServiceError("Limit must be between 1 and 500.")

        try:
            with self.database.get_connection() as connection:

                if category:
                    rows = connection.execute(
                        """
                        SELECT
                            id,
                            memory_text,
                            category,
                            importance,
                            source_conversation_id,
                            created_at,
                            updated_at
                        FROM user_memories
                        WHERE user_id = %s
                          AND is_active = TRUE
                          AND category = %s
                        ORDER BY importance DESC, updated_at DESC
                        LIMIT %s;
                        """,
                        (user_id, category.lower(), limit),
                    ).fetchall()

                else:
                    rows = connection.execute(
                        """
                        SELECT
                            id,
                            memory_text,
                            category,
                            importance,
                            source_conversation_id,
                            created_at,
                            updated_at
                        FROM user_memories
                        WHERE user_id = %s
                          AND is_active = TRUE
                        ORDER BY importance DESC, updated_at DESC
                        LIMIT %s;
                        """,
                        (user_id, limit),
                    ).fetchall()

            return [
                {
                    "id": row[0],
                    "memory_text": row[1],
                    "category": row[2],
                    "importance": row[3],
                    "source_conversation_id": (
                        str(row[4]) if row[4] else None
                    ),
                    "created_at": row[5],
                    "updated_at": row[6],
                }
                for row in rows
            ]

        except psycopg.Error as error:
            raise MemoryServiceError(
                "Failed to retrieve long-term memories."
            ) from error

    def search_memories(
        self,
        query: str,
        user_id: str = DEFAULT_USER_ID,
        limit: int = 10,
    ) -> list[dict]:
        """Search active memories using keyword matching."""

        if not isinstance(query, str) or not query.strip():
            raise MemoryServiceError("Search query cannot be empty.")

        if not isinstance(limit, int) or isinstance(limit, bool):
            raise MemoryServiceError("Limit must be an integer.")

        if limit < 1 or limit > 100:
            raise MemoryServiceError("Limit must be between 1 and 100.")

        try:
            with self.database.get_connection() as connection:
                rows = connection.execute(
                    """
                    SELECT
                        id,
                        memory_text,
                        category,
                        importance,
                        created_at,
                        updated_at
                    FROM user_memories
                    WHERE user_id = %s
                      AND is_active = TRUE
                      AND memory_text ILIKE %s
                    ORDER BY importance DESC, updated_at DESC
                    LIMIT %s;
                    """,
                    (user_id, f"%{query.strip()}%", limit),
                ).fetchall()

            return [
                {
                    "id": row[0],
                    "memory_text": row[1],
                    "category": row[2],
                    "importance": row[3],
                    "created_at": row[4],
                    "updated_at": row[5],
                }
                for row in rows
            ]

        except psycopg.Error as error:
            raise MemoryServiceError(
                "Failed to search long-term memories."
            ) from error

    def update_memory(
        self,
        memory_id: int,
        memory_text: str,
        user_id: str = DEFAULT_USER_ID,
        category: str = None,
        importance: int = None,
    ) -> bool:
        """Update an existing active memory."""

        if not isinstance(memory_text, str) or not memory_text.strip():
            raise MemoryServiceError("Memory content cannot be empty.")

        if (
            importance is not None
            and (
                not isinstance(importance, int)
                or isinstance(importance, bool)
                or not 1 <= importance <= 5
            )
        ):
            raise MemoryServiceError(
                "Memory importance must be between 1 and 5."
            )

        try:
            with self.database.get_connection() as connection:
                row = connection.execute(
                    """
                    UPDATE user_memories
                    SET memory_text = %s,
                        category = COALESCE(%s, category),
                        importance = COALESCE(%s, importance),
                        updated_at = NOW()
                    WHERE id = %s
                      AND user_id = %s
                      AND is_active = TRUE
                    RETURNING id;
                    """,
                    (
                        memory_text.strip(),
                        category.lower() if category else None,
                        importance,
                        memory_id,
                        user_id,
                    ),
                ).fetchone()

            return row is not None

        except psycopg.Error as error:
            raise MemoryServiceError(
                "Failed to update the memory."
            ) from error

    def delete_memory(
        self,
        memory_id: int,
        user_id: str = DEFAULT_USER_ID,
    ) -> bool:
        """Permanently delete a memory belonging to the user."""

        try:
            with self.database.get_connection() as connection:
                row = connection.execute(
                    """
                    DELETE FROM user_memories
                    WHERE id = %s AND user_id = %s
                    RETURNING id;
                    """,
                    (memory_id, user_id),
                ).fetchone()

            return row is not None

        except psycopg.Error as error:
            raise MemoryServiceError(
                "Failed to delete the memory."
            ) from error
