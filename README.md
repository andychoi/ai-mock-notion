# Mock Notion MCP Server

A drop-in replacement for the [official Notion MCP server](https://github.com/makenotion/notion-mcp-server) for testing AI agents. All 22 `API-*` tools, backed by an in-memory store with optional JSON persistence.

## Quick Start

```json
{
  "mcpServers": {
    "notion": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/ai-mock-notion", "python", "-m", "mock_notion"]
    }
  }
}
```

### With persistence

```json
{
  "mcpServers": {
    "notion": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/ai-mock-notion", "python", "-m", "mock_notion", "--persist", "/tmp/notion-state.json"]
    }
  }
}
```

### With seed data

```json
{
  "mcpServers": {
    "notion": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/ai-mock-notion", "python", "-m", "mock_notion", "--seed", "/path/to/seed.json"]
    }
  }
}
```

## Tools

All 22 tools from the official Notion MCP server v2.0.0:

| Tool | Description |
|------|-------------|
| API-get-self | Get bot user |
| API-get-user | Get user by ID |
| API-get-users | List users |
| API-post-search | Search by title |
| API-retrieve-a-page | Get page |
| API-post-page | Create page |
| API-patch-page | Update page |
| API-retrieve-a-page-property | Get page property |
| API-move-page | Move page |
| API-retrieve-a-block | Get block |
| API-get-block-children | Get block children |
| API-patch-block-children | Append blocks |
| API-update-a-block | Update block |
| API-delete-a-block | Delete block |
| API-retrieve-a-data-source | Get data source |
| API-create-a-data-source | Create data source |
| API-update-a-data-source | Update data source |
| API-query-data-source | Query with filters/sorts |
| API-retrieve-a-database | Get database |
| API-list-data-source-templates | List templates |
| API-retrieve-a-comment | Get comments |
| API-create-a-comment | Create comment |

## Supported Data Model

**Block types:** paragraph, heading_1/2/3, bulleted_list_item, numbered_list_item, to_do, toggle, code, divider, quote, callout

**Property types:** title, rich_text, number, checkbox, select, multi_select, date, url, email, status

**Query features:** Property filters (equals, contains, greater_than, less_than, is_empty, etc.), compound filters (and/or), sorts, cursor-based pagination

## Development

```bash
uv sync --dev
uv run pytest -v
```
