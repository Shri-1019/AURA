
from contextlib import AsyncExitStack
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPClient:
    """Manages a connection to an external MCP server over STDIO."""

    def __init__(
        self,
        command: str,
        args: list[str] | None = None,
        env: dict[str, str] | None = None,
    ):
        self.server_params = StdioServerParameters(
            command=command,
            args=args or [],
            env=env,
        )
        self._exit_stack = AsyncExitStack()
        self.session: ClientSession | None = None

    async def connect(self) -> None:
        """Start the MCP server and initialize the client session."""
        if self.session is not None:
            return

        try:
            read_stream, write_stream = await self._exit_stack.enter_async_context(
                stdio_client(self.server_params)
            )

            self.session = await self._exit_stack.enter_async_context(
                ClientSession(read_stream, write_stream)
            )

            await self.session.initialize()

        except Exception:
            await self._exit_stack.aclose()
            self._exit_stack = AsyncExitStack()
            self.session = None
            raise

    async def list_tools(self) -> list[dict[str, Any]]:
        """Discover tools exposed by the connected MCP server."""
        if self.session is None:
            raise RuntimeError("MCP client is not connected.")

        result = await self.session.list_tools()

        return [
            tool.model_dump(mode="json")
            for tool in result.tools
        ]

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute a tool exposed by the connected MCP server."""
        if self.session is None:
            raise RuntimeError("MCP client is not connected.")

        result = await self.session.call_tool(
            name,
            arguments=arguments or {},
        )

        return result.model_dump(mode="json")

    async def disconnect(self) -> None:
        """Close the MCP connection and release resources."""
        await self._exit_stack.aclose()
        self._exit_stack = AsyncExitStack()
        self.session = None

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        await self.disconnect()
