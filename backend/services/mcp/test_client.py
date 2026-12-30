
import asyncio
import sys
from pathlib import Path

from services.mcp.client import MCPClient

async def main():
    server_path = Path(__file__).with_name("test_server.py")

    client = MCPClient(
        command=sys.executable,
        args=[str(server_path)],
    )

    try:
        await client.connect()
        print("MCP connection successful!")

        tools = await client.list_tools()
        print("\nDiscovered tools:")

        for tool in tools:
            print(f"- {tool['name']}")

        calculation = await client.call_tool(
            "calculate_total",
            {"price": 250.0, "quantity": 4},
        )
        print("\nCalculation result:", calculation)

        search = await client.call_tool(
            "search_knowledge",
            {"query": "What is AURA?"},
        )
        print("\nKnowledge search result:", search)

    finally:
        await client.disconnect()
        print("\nMCP connection closed.")


if __name__ == "__main__":
    asyncio.run(main())
