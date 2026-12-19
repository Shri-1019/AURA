from pathlib import Path
from dotenv import load_dotenv
from pprint import pprint

load_dotenv(Path(".env"))

from services.gemini_service import GeminiService
from services.memory import MemoryExtractionService

gemini = GeminiService()
extractor = MemoryExtractionService(
    gemini_service=gemini
)

test_messages = [
    {
        "role": "user",
        "content": (
            "I am studying Business Data Analytics at university. "
            "I regularly use Power BI, Python and SQL. "
            "I am currently working on a sales analytics dashboard "
            "as part of my internship."
        )
    },
    {
        "role": "assistant",
        "content": (
            "Those are useful skills for a data analytics career. "
            "What are you hoping to achieve?"
        )
    },
    {
        "role": "user",
        "content": (
            "My goal is to become a data scientist. "
            "I also prefer practical, hands-on learning."
        )
    }
]

try:
    print("\nStarting Gemini memory extraction...\n")

    memories = extractor.extract_memories(test_messages)

    print("EXTRACTED MEMORIES:")
    pprint(memories, sort_dicts=False)

    print("\nTOTAL MEMORIES:", len(memories))

    if memories:
        print("\nGEMINI MEMORY EXTRACTION TEST PASSED.")
    else:
        print("\nNo memories extracted. Review the Gemini response.")

except Exception as error:
    print("\nMEMORY EXTRACTION TEST FAILED:")
    print(type(error).__name__, str(error))
