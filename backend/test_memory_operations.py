from services.database_service import DatabaseService
from services.memory import MemoryService

db = DatabaseService()
memory = MemoryService(db)

conversation_id = None
memory_id = None

try:
    # 1. Create a conversation
    conversation_id = memory.create_conversation(
        title="AURA Memory Test"
    )
    print("1. Conversation created:", conversation_id)

    # 2. Save conversation messages
    memory.save_message(
        conversation_id,
        "user",
        "I am learning Power BI."
    )

    memory.save_message(
        conversation_id,
        "assistant",
        "That's great! Keep practising."
    )
    print("2. Messages saved successfully.")

    # 3. Retrieve conversation history
    messages = memory.get_messages(conversation_id)
    assert len(messages) == 2
    print("3. Conversation history retrieved:", len(messages), "messages")

    # 4. Store a long-term memory
    memory_id = memory.add_memory(
        memory_text="The user is learning Power BI.",
        category="learning",
        source_conversation_id=conversation_id,
        importance=4
    )
    print("4. Long-term memory stored:", memory_id)

    # 5. Search for the memory
    results = memory.search_memories("Power BI")
    assert any(item["id"] == memory_id for item in results)
    print("5. Memory search successful.")

    # 6. Update the memory
    updated = memory.update_memory(
        memory_id,
        "The user is actively learning Power BI and DAX."
    )
    assert updated
    print("6. Memory updated successfully.")

    # 7. Retrieve stored memories
    memories = memory.list_memories()
    assert any(item["id"] == memory_id for item in memories)
    print("7. Memory retrieval successful.")

    # 8. Delete the test memory
    deleted = memory.delete_memory(memory_id)
    assert deleted
    print("8. Memory deleted successfully.")

    print("\nALL MEMORY OPERATIONS PASSED.")

finally:
    # Remove the temporary test conversation and its messages.
    if conversation_id:
        import uuid

        with db.get_connection() as connection:
            connection.execute(
                "DELETE FROM conversations WHERE id = %s",
                (uuid.UUID(conversation_id),)
            )
