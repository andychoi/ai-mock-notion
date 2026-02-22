"""Integration test: run the server as a subprocess and talk to it via MCP client."""

import json

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@pytest.mark.asyncio
async def test_full_round_trip():
    """Create a page, add blocks, search for it -- all via MCP protocol."""
    server_params = StdioServerParameters(
        command="uv",
        args=["run", "python", "-m", "mock_notion"],
    )
    async with stdio_client(server_params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()

            # List tools -- should be 22
            tools = await session.list_tools()
            tool_names = [t.name for t in tools.tools]
            assert len(tool_names) == 22
            assert "API-get-self" in tool_names
            assert "API-post-page" in tool_names

            # Create a page
            result = await session.call_tool("API-post-page", {
                "parent": {"page_id": "root"},
                "properties": {
                    "title": {
                        "title": [
                            {
                                "type": "text",
                                "text": {"content": "Integration Test"},
                            }
                        ]
                    }
                },
            })
            page = json.loads(result.content[0].text)
            assert page["object"] == "page"
            page_id = page["id"]

            # Add blocks
            await session.call_tool("API-patch-block-children", {
                "block_id": page_id,
                "children": [
                    {
                        "type": "paragraph",
                        "paragraph": {
                            "rich_text": [
                                {
                                    "type": "text",
                                    "text": {
                                        "content": "Hello from integration test"
                                    },
                                }
                            ]
                        },
                    },
                ],
            })

            # Get block children
            result = await session.call_tool("API-get-block-children", {
                "block_id": page_id,
            })
            children = json.loads(result.content[0].text)
            assert len(children["results"]) == 1

            # Search
            result = await session.call_tool("API-post-search", {
                "query": "Integration",
            })
            search = json.loads(result.content[0].text)
            assert len(search["results"]) == 1
