# Mock Notion MCP Server — Design Document

**Date**: 2026-02-21
**Status**: Approved

## Purpose

A drop-in replacement for the official Notion MCP server (`@notionhq/notion-mcp-server`) for testing AI agents. In-memory store with optional JSON file persistence. Compatible with all 22 `API-*` tools from the local Notion MCP server.

## Architecture

```
ai-mock-notion/
├── pyproject.toml
├── src/
│   └── mock_notion/
│       ├── __init__.py
│       ├── __main__.py        # Entry point
│       ├── server.py          # MCP server, tool registration
│       ├── store.py           # In-memory store + optional persistence
│       └── models.py          # Pydantic models for inputs/outputs
└── tests/
    └── test_tools.py
```

**Hybrid approach**: Simple dict-based store, Pydantic validation at tool input/output boundaries.

## Data Model

In-memory store structure:

```python
{
    "users": {uuid: user_object},
    "pages": {uuid: page_object},
    "blocks": {uuid: block_object},
    "data_sources": {uuid: data_source_object},
    "databases": {uuid: database_object},
    "comments": {uuid: comment_object},
    "children": {parent_uuid: [child_uuid, ...]},
}
```

### Supported Block Types

paragraph, heading_1, heading_2, heading_3, bulleted_list_item, numbered_list_item, to_do, toggle, code, divider, quote, callout

### Supported Property Types

title, rich_text, number, checkbox, select, multi_select, date, url, email, status

### Rich Text

Stored as Notion rich text arrays. Plain strings auto-wrapped into `[{"type": "text", "text": {"content": str}}]`.

## Tool Coverage (22 Tools)

| Tool | Method | Description |
|------|--------|-------------|
| API-get-self | GET | Returns mock bot user |
| API-get-user | GET | Get user by ID |
| API-get-users | GET | List all users |
| API-post-search | POST | Search titles (substring match) |
| API-retrieve-a-page | GET | Get page by ID |
| API-post-page | POST | Create a page |
| API-patch-page | PATCH | Update page properties |
| API-retrieve-a-page-property | GET | Get specific property |
| API-move-page | POST | Move page to new parent |
| API-retrieve-a-block | GET | Get block by ID |
| API-get-block-children | GET | Get block's children |
| API-patch-block-children | PATCH | Append children to block |
| API-update-a-block | PATCH | Update a block |
| API-delete-a-block | DELETE | Delete (trash) a block |
| API-retrieve-a-data-source | GET | Get data source schema |
| API-create-a-data-source | POST | Create data source |
| API-update-a-data-source | PATCH | Update data source |
| API-query-data-source | POST | Query with filters/sorts |
| API-retrieve-a-database | GET | Get database metadata |
| API-list-data-source-templates | GET | Returns empty list |
| API-retrieve-a-comment | GET | Get comments for page/block |
| API-create-a-comment | POST | Create comment |

## Query Support

`API-query-data-source` supports:
- Property filters: equals, does_not_equal, contains, does_not_contain, greater_than, less_than, is_empty, is_not_empty
- Compound filters: and, or
- Sorts: ascending/descending on any property
- Pagination: start_cursor, page_size

## Persistence

- Default: in-memory only
- `--persist /path/to/state.json`: load on startup, save after every mutation
- `--seed /path/to/seed.json`: pre-populate store on startup

## Transport

stdio (same as official server). Drop-in MCP config replacement:

```json
{
  "mcpServers": {
    "notion": {
      "command": "python",
      "args": ["-m", "mock_notion"],
      "env": {}
    }
  }
}
```

## Decisions

- **Python + mcp SDK**: User preference
- **Hybrid A+B architecture**: Simple dict store, Pydantic at boundaries
- **Core subset of Notion model**: Covers the block/property types most commonly used by AI agents
- **Configurable persistence**: In-memory default, optional file-based
