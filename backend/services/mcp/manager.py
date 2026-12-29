from typing import Any

from services.mcp.client import MCPClient


class MCPManager:
    """Manages approved MCP server connections."""

    def __init__(self):
        self.clients: dict[str, MCPClient] = {}

    async def connect_server(
        self,
        server_name: str,
        command: str,
        args: list[str] | None = None,
    ) -> None:
        if server_name in self.clients:
            raise ValueError(f"MCP server '{server_name}' is already connected.")

        client = MCPClient(command=command, args=args)

        try:
            await client.connect()
            self.clients[server_name] = client
        except Exception:
            await client.disconnect()
            raise

    async def list_tools(self, server_name: str) -> list[dict[str, Any]]:
        client = self.clients.get(server_name)

        if client is None:
            raise ValueError(f"MCP server '{server_name}' is not connected.")

        return await client.list_tools()

    async def disconnect_server(self, server_name: str) -> None:
        client = self.clients.pop(server_name, None)

        if client is not None:
            await client.disconnect()

    async def disconnect_all(self) -> None:
        for server_name in list(self.clients):
            await self.disconnect_server(server_name)

    async def call_tool(
        self,
        server_name: str,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        client = self.clients.get(server_name)

        if client is None:
            raise ValueError(
                f"MCP server '{server_name}' is not connected."
            )

        return await client.call_tool(tool_name, arguments)