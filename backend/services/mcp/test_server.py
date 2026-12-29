
from mcp.server import MCPServer

mcp = MCPServer("AURA Test Server")


@mcp.tool()
def calculate_total(price: float, quantity: int) -> float:
    """Calculate the total price from unit price and quantity."""
    return price * quantity


@mcp.tool()
def search_knowledge(query: str) -> str:
    """Return a test response for an AURA knowledge search."""
    return f"AURA MCP received your query: {query}"


if __name__ == "__main__":
    mcp.run(transport="stdio")
