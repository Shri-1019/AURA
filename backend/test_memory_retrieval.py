from services.database_service import DatabaseService
from services.memory import (
    MemoryService,
    MemoryRetrievalService,
)
from services.gemini_service import GeminiService
import uuid

db = DatabaseService()
memory = MemoryService(db)

retriever = MemoryRetrievalService(
    memory_service=memory,
    gemini_service=GeminiService(),
)

conversation_id = None
memory_ids = []

try:
    # 1. Create temporary conversation
    conversation_id = memory.create_conversation(
        title="Memory Retrieval Test"
    )

    # 2. Store test memories
    test_memories = [
        {
            "memory_text": "The user regularly uses Power BI, Python and SQL.",
            "category": "skills",
            "importance": 4,
        },
        {
            "memory_text": "The user wants to become a data scientist.",
            "category": "goals",
            "importance": 5,
        },
        {
            "memory_text": "The user prefers practical, hands-on learning.",
            "category": "preferences",
            "importance": 3,
        },
    ]

    for item in test_memories:
        memory_id = memory.add_memory(
            memory_text=item["memory_text"],
            category=item["category"],
            importance=item["importance"],
            source_conversation_id=conversation_id,
        )
        memory_ids.append(memory_id)

    print("1. Three test memories stored.")

    # 3. Test relevant retrieval
    print("\nTesting relevant memory retrieval...")

    relevant_results = retriever.retrieve_memories(
        query="Which analytics and programming tools do I use?",
        limit=3,
    )

    print("\nRELEVANT MEMORIES:")
    for item in relevant_results:
        print("-", item["memory_text"])

    assert any(
        "Power BI" in item["memory_text"]
        for item in relevant_results
    ), "Expected the Power BI memory to be retrieved."

    print("\n2. Relevant memory retrieval PASSED.")

    # 4. Test unrelated retrieval
    print("\nTesting unrelated memory retrieval...")

    unrelated_results = retriever.retrieve_memories(
        query="What is the capital of Japan?",
        limit=3,
    )

    print("\nUNRELATED QUERY RESULTS:")
    print(unrelated_results)

    assert not unrelated_results, (
        "Unexpected memories returned for an unrelated question."
    )

    print("\n3. Unrelated memory filtering PASSED.")

    print("\nALL MEMORY RETRIEVAL TESTS PASSED.")

finally:
    # Clean up temporary test data.
    if conversation_id:
        with db.get_connection() as connection:
            connection.execute(
                "DELETE FROM user_memories WHERE id = ANY(%s)",
                (memory_ids,),
            )
            connection.execute(
                "DELETE FROM conversations WHERE id = %s",
                (uuid.UUID(conversation_id),),
            )

    print("\nTemporary test data cleaned up.")
