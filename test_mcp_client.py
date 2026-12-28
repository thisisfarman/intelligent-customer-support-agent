
import asyncio

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


server_params = StdioServerParameters(
    command="python",
    args=["-m", "src.MCP.policy_mcp"]
)


async def main():

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            await session.initialize()

            # 1. Discover tools
            tools = await session.list_tools()

            print("\nAVAILABLE TOOLS:")

            for tool in tools.tools:
                print("-", tool.name)

            # 2. Discover resources
            resources = await session.list_resources()

            print("\nAVAILABLE RESOURCES:")

            for resource in resources.resources:
                print("-", resource.uri)

            # 3. Read refund policy resource
            print("\nCOMPLETE REFUND POLICY:")

            policy = await session.read_resource(
                "company://policies/refunds"
            )

            for item in policy.contents:
                print(item.text)

            # 4. Search policy using tool
            print("\nSEARCHING REFUND POLICY:")

            result = await session.call_tool(
                "search_refund_policy",
                arguments={"query": "30 calendar days"}
            )

            print(result)


asyncio.run(main())
