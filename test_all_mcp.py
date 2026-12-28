
import asyncio

from langchain.mcp import MCPAdapter


# Step 1: Configure all three MCP servers

config = {
    "mcpServers": {

        "customer": {
            "command": "python",
            "args": [
                "-m",
                "src.MCP.customer_service_mcp"
            ]
        },

        "policy": {
            "command": "python",
            "args": [
                "-m",
                "src.MCP.policy_mcp"
            ]
        },

        "email": {
            "command": "python",
            "args": [
                "-m",
                "src.MCP.email_mcp"
            ]
        }

    }
}


async def main():

    # Step 2: Connect to all MCP servers
    async with MCPAdapter(config) as adapter:

        print("\nCONNECTED TO MCP SERVERS")

        # Step 3: Discover tools from all servers
        tools = await adapter.list_tools()

        print("\nAVAILABLE TOOLS:")

        for tool in tools:
            print("\nTool:", tool.name)
            print("Description:", tool.description)

        print("\nTotal tools:", len(tools))


if __name__ == "__main__":
    asyncio.run(main())
