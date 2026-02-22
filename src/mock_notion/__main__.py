"""Entry point: python -m mock_notion"""
from mock_notion.server import mcp

mcp.run(transport="stdio")
