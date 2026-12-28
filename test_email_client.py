import asyncio
import json

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

server_params = StdioServerParameters(
    command="python",
    args=["-m", "src.MCP.email_mcp"],
)


async def main():
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Discover tools
            tools = await session.list_tools()
            print("\nAVAILABLE EMAIL TOOLS:")
            for tool in tools.tools:
                print("-", tool.name)

            # Create a test draft
            print("\nCREATING EMAIL DRAFT:")
            draft_result = await session.call_tool(
                "create_email_draft",
                arguments={
                    "recipient": "your_test_email@gmail.com",
                    "subject": "Test Email from MCP",
                    "body": "Hello! This email draft was created using our MCP server.",
                },
            )
            print(draft_result)

            if draft_result.is_error:
                print("Draft creation failed:", draft_result.content)
                return

            # Extract draft ID (prefer structured_content, fall back to JSON TextContent)
            draft = draft_result.structured_content
            if not draft and draft_result.content:
                text_blocks = [
                    block.text for block in draft_result.content if getattr(block, "text", None)
                ]
                if text_blocks:
                    draft = json.loads(text_blocks[0])

            if not draft or "draft_id" not in draft:
                print("Could not retrieve draft ID")
                return

            draft_id = draft["draft_id"]

            # Check status
            print("\nCHECKING EMAIL STATUS:")
            status_result = await session.call_tool(
                "get_email_status",
                arguments={"draft_id": draft_id},
            )
            print(status_result)


asyncio.run(main())