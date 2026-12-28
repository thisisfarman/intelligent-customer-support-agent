
from pathlib import Path
from mcp.server import MCPServer

mcp = MCPServer("Company Policy MCP Server")


BASE_DIR = Path(__file__).resolve().parents[2]


POLICY_FILE = BASE_DIR / "documents" / "refund_policy.md"


def read_policy() -> str:
    """Read the complete refund policy."""

    if not POLICY_FILE.exists():
        raise FileNotFoundError("Refund policy document not found")

    return POLICY_FILE.read_text(encoding="utf-8")



@mcp.resource(
    "company://policies/refunds",
    mime_type="text/markdown"
)
def refund_policy() -> str:
    return read_policy()



@mcp.tool()
def search_refund_policy(query: str) -> dict:
    if not query or not query.strip():
        return {"error": "Search query cannot be empty"}

    policy = read_policy()

    
    paragraphs = [
        paragraph.strip()
        for paragraph in policy.split("\n\n")
        if paragraph.strip()
    ]

 
    matches = []

    for paragraph in paragraphs:
        if query.lower() in paragraph.lower():
            matches.append(paragraph)

    if not matches:
        return {
            "query": query,
            "results": [],
            "message": "No matching policy information found"
        }

    return {
        "query": query,
        "results": matches
    }


if __name__ == "__main__":
    mcp.run()
