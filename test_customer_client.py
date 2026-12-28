
import asyncio

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


server_params = StdioServerParameters(
    command="python",
    args=["-m", "src.MCP.customer_service_mcp"]
)


async def main():

    async with stdio_client(server_params) as (read, write):

        async with ClientSession(read, write) as session:

            await session.initialize()

            tools = await session.list_tools()

            print("AVAILABLE TOOLS:")

            for tool in tools.tools:
                print("-", tool.name)

            print("\nCUSTOMER DETAILS:")

            customer = await session.call_tool(
                "get_customer",
                arguments={"customer_id": "CUST001"}
            )

            print(customer)

            print("\nCUSTOMER ORDERS:")

            orders = await session.call_tool(
                "get_customer_orders",
                arguments={"customer_id": "CUST001"}
            )

            print(orders)

            print("\nREFUND ELIGIBILITY:")

            refund = await session.call_tool(
                "check_refund_eligibility",
                arguments={"order_id": "ORD101"}
            )

            print(refund)


asyncio.run(main())
