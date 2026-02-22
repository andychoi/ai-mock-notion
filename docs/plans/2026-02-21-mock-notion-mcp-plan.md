# Mock Notion MCP Server — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Python MCP server that exposes all 22 `API-*` tools compatible with the official Notion MCP server, backed by an in-memory store with optional JSON file persistence.

**Architecture:** FastMCP high-level API with decorator-based tool registration. Simple dict store in `store.py`, Pydantic models for tool I/O in `models.py`. Lifespan context manager for store initialization and persistence.

**Tech Stack:** Python 3.12+, `mcp` SDK (FastMCP), Pydantic v2, pytest + pytest-asyncio

---

### Task 1: Project Scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `src/mock_notion/__init__.py`
- Create: `src/mock_notion/__main__.py`
- Create: `tests/__init__.py`

**Step 1: Create pyproject.toml**

```toml
[project]
name = "mock-notion"
version = "0.1.0"
description = "Mock Notion MCP server for testing AI agents"
requires-python = ">=3.12"
dependencies = [
    "mcp[cli]>=1.0.0",
    "pydantic>=2.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "pytest-asyncio>=0.25",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.pytest.ini_options]
asyncio_mode = "auto"
```

**Step 2: Create package files**

`src/mock_notion/__init__.py`:
```python
"""Mock Notion MCP server for testing AI agents."""
```

`src/mock_notion/__main__.py`:
```python
"""Entry point: python -m mock_notion"""
from mock_notion.server import mcp

mcp.run(transport="stdio")
```

`tests/__init__.py`: empty file

**Step 3: Install dependencies**

Run: `cd /Users/andymini/ai/ai-mock-notion && uv init --no-readme && uv add "mcp[cli]>=1.0.0" "pydantic>=2.0.0" && uv add --dev "pytest>=8.0" "pytest-asyncio>=0.25"`
Note: If `uv init` conflicts with existing pyproject.toml, just use `uv add` directly.

**Step 4: Commit**

```bash
git add pyproject.toml src/ tests/ uv.lock
git commit -m "scaffold: project structure and dependencies"
```

---

### Task 2: Store — Core Data Structure and CRUD

**Files:**
- Create: `src/mock_notion/store.py`
- Create: `tests/test_store.py`

**Step 1: Write failing tests for the store**

```python
# tests/test_store.py
import pytest
from mock_notion.store import NotionStore


class TestStorePages:
    def setup_method(self):
        self.store = NotionStore()

    def test_create_page_returns_page_with_id(self):
        page = self.store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Test Page"}}]}},
        )
        assert "id" in page
        assert page["object"] == "page"
        assert page["properties"]["title"]["title"][0]["text"]["content"] == "Test Page"

    def test_get_page_by_id(self):
        page = self.store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Test"}}]}},
        )
        retrieved = self.store.get_page(page["id"])
        assert retrieved["id"] == page["id"]

    def test_get_page_not_found_raises(self):
        with pytest.raises(KeyError):
            self.store.get_page("nonexistent-id")

    def test_update_page_properties(self):
        page = self.store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Old"}}]}},
        )
        updated = self.store.update_page(
            page["id"],
            properties={"title": {"title": [{"type": "text", "text": {"content": "New"}}]}},
        )
        assert updated["properties"]["title"]["title"][0]["text"]["content"] == "New"

    def test_search_pages_by_title(self):
        self.store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Meeting Notes"}}]}},
        )
        self.store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Shopping List"}}]}},
        )
        results = self.store.search(query="Meeting")
        assert len(results["results"]) == 1
        assert results["results"][0]["properties"]["title"]["title"][0]["text"]["content"] == "Meeting Notes"


class TestStoreBlocks:
    def setup_method(self):
        self.store = NotionStore()

    def test_append_and_get_block_children(self):
        page = self.store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Test"}}]}},
        )
        blocks = self.store.append_block_children(
            page["id"],
            children=[
                {"type": "paragraph", "paragraph": {"rich_text": [{"type": "text", "text": {"content": "Hello"}}]}},
            ],
        )
        assert len(blocks["results"]) == 1
        children = self.store.get_block_children(page["id"])
        assert len(children["results"]) == 1
        assert children["results"][0]["type"] == "paragraph"

    def test_get_block_by_id(self):
        page = self.store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Test"}}]}},
        )
        appended = self.store.append_block_children(
            page["id"],
            children=[
                {"type": "paragraph", "paragraph": {"rich_text": [{"type": "text", "text": {"content": "Hi"}}]}},
            ],
        )
        block_id = appended["results"][0]["id"]
        block = self.store.get_block(block_id)
        assert block["type"] == "paragraph"

    def test_update_block(self):
        page = self.store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Test"}}]}},
        )
        appended = self.store.append_block_children(
            page["id"],
            children=[
                {"type": "paragraph", "paragraph": {"rich_text": [{"type": "text", "text": {"content": "Old"}}]}},
            ],
        )
        block_id = appended["results"][0]["id"]
        updated = self.store.update_block(
            block_id,
            paragraph={"rich_text": [{"type": "text", "text": {"content": "New"}}]},
        )
        assert updated["paragraph"]["rich_text"][0]["text"]["content"] == "New"

    def test_delete_block(self):
        page = self.store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Test"}}]}},
        )
        appended = self.store.append_block_children(
            page["id"],
            children=[
                {"type": "paragraph", "paragraph": {"rich_text": [{"type": "text", "text": {"content": "Bye"}}]}},
            ],
        )
        block_id = appended["results"][0]["id"]
        deleted = self.store.delete_block(block_id)
        assert deleted["archived"] is True


class TestStoreUsers:
    def setup_method(self):
        self.store = NotionStore()

    def test_get_self_returns_bot_user(self):
        user = self.store.get_self()
        assert user["type"] == "bot"
        assert user["object"] == "user"

    def test_get_users_includes_bot(self):
        result = self.store.get_users()
        assert len(result["results"]) >= 1
        assert any(u["type"] == "bot" for u in result["results"])
```

**Step 2: Run tests to verify they fail**

Run: `cd /Users/andymini/ai/ai-mock-notion && uv run pytest tests/test_store.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'mock_notion.store'`

**Step 3: Implement the store**

```python
# src/mock_notion/store.py
"""In-memory store for mock Notion data."""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _new_id() -> str:
    return str(uuid.uuid4())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _extract_title_text(properties: dict) -> str:
    """Extract plain text from a page's title property."""
    for prop in properties.values():
        if "title" in prop:
            parts = prop["title"]
            return "".join(
                part.get("text", {}).get("content", "") for part in parts
            )
    return ""


class NotionStore:
    """Simple dict-backed Notion data store."""

    def __init__(self) -> None:
        self._pages: dict[str, dict] = {}
        self._blocks: dict[str, dict] = {}
        self._data_sources: dict[str, dict] = {}
        self._databases: dict[str, dict] = {}
        self._comments: dict[str, dict] = {}
        self._users: dict[str, dict] = {}
        self._children: dict[str, list[str]] = {}
        self._persist_path: Path | None = None

        # Create default bot user
        bot_id = _new_id()
        self._bot_id = bot_id
        self._users[bot_id] = {
            "object": "user",
            "id": bot_id,
            "type": "bot",
            "name": "Mock Notion Bot",
            "bot": {"owner": {"type": "workspace", "workspace": True}},
        }

    # ── Persistence ──────────────────────────────────────────

    def set_persist_path(self, path: str | Path) -> None:
        self._persist_path = Path(path)

    def load(self) -> None:
        if self._persist_path and self._persist_path.exists():
            data = json.loads(self._persist_path.read_text())
            self._pages = data.get("pages", {})
            self._blocks = data.get("blocks", {})
            self._data_sources = data.get("data_sources", {})
            self._databases = data.get("databases", {})
            self._comments = data.get("comments", {})
            self._users = data.get("users", {})
            self._children = data.get("children", {})
            self._bot_id = data.get("bot_id", self._bot_id)

    def save(self) -> None:
        if self._persist_path:
            self._persist_path.parent.mkdir(parents=True, exist_ok=True)
            self._persist_path.write_text(json.dumps({
                "pages": self._pages,
                "blocks": self._blocks,
                "data_sources": self._data_sources,
                "databases": self._databases,
                "comments": self._comments,
                "users": self._users,
                "children": self._children,
                "bot_id": self._bot_id,
            }, indent=2))

    def _maybe_save(self) -> None:
        if self._persist_path:
            self.save()

    def load_seed(self, path: str | Path) -> None:
        data = json.loads(Path(path).read_text())
        for page in data.get("pages", []):
            if "id" not in page:
                page["id"] = _new_id()
            self._pages[page["id"]] = page
        for block in data.get("blocks", []):
            if "id" not in block:
                block["id"] = _new_id()
            self._blocks[block["id"]] = block
        for ds in data.get("data_sources", []):
            if "id" not in ds:
                ds["id"] = _new_id()
            self._data_sources[ds["id"]] = ds

    # ── Users ────────────────────────────────────────────────

    def get_self(self) -> dict:
        return self._users[self._bot_id]

    def get_user(self, user_id: str) -> dict:
        if user_id not in self._users:
            raise KeyError(f"User not found: {user_id}")
        return self._users[user_id]

    def get_users(self, start_cursor: str | None = None, page_size: int = 100) -> dict:
        users = list(self._users.values())
        return _paginate(users, start_cursor, page_size, "user")

    # ── Pages ────────────────────────────────────────────────

    def create_page(
        self,
        parent: dict,
        properties: dict,
        children: list[dict] | None = None,
        icon: dict | None = None,
        cover: dict | None = None,
    ) -> dict:
        page_id = _new_id()
        now = _now()
        page = {
            "object": "page",
            "id": page_id,
            "created_time": now,
            "last_edited_time": now,
            "created_by": {"object": "user", "id": self._bot_id},
            "last_edited_by": {"object": "user", "id": self._bot_id},
            "parent": parent,
            "archived": False,
            "in_trash": False,
            "properties": properties,
            "url": f"https://www.notion.so/mock/{page_id}",
        }
        if icon:
            page["icon"] = icon
        if cover:
            page["cover"] = cover
        self._pages[page_id] = page

        # If parent is a data_source, track as a child of that data_source
        if "database_id" in parent:
            ds_id = parent["database_id"]
            self._children.setdefault(ds_id, []).append(page_id)

        # If children blocks were provided, append them
        if children:
            self.append_block_children(page_id, children)

        self._maybe_save()
        return page

    def get_page(self, page_id: str) -> dict:
        if page_id not in self._pages:
            raise KeyError(f"Page not found: {page_id}")
        return self._pages[page_id]

    def update_page(
        self,
        page_id: str,
        properties: dict | None = None,
        archived: bool | None = None,
        in_trash: bool | None = None,
        icon: dict | None = None,
        cover: dict | None = None,
    ) -> dict:
        page = self.get_page(page_id)
        if properties:
            page["properties"].update(properties)
        if archived is not None:
            page["archived"] = archived
        if in_trash is not None:
            page["in_trash"] = in_trash
        if icon is not None:
            page["icon"] = icon
        if cover is not None:
            page["cover"] = cover
        page["last_edited_time"] = _now()
        self._maybe_save()
        return page

    def get_page_property(self, page_id: str, property_id: str) -> dict:
        page = self.get_page(page_id)
        props = page.get("properties", {})
        if property_id in props:
            return props[property_id]
        # Try by property name
        for name, val in props.items():
            if val.get("id") == property_id:
                return val
        raise KeyError(f"Property not found: {property_id}")

    def move_page(self, page_id: str, parent: dict) -> dict:
        page = self.get_page(page_id)
        old_parent = page.get("parent", {})
        # Remove from old parent's children list
        old_parent_id = old_parent.get("page_id") or old_parent.get("database_id")
        if old_parent_id and old_parent_id in self._children:
            children = self._children[old_parent_id]
            if page_id in children:
                children.remove(page_id)
        # Update parent
        page["parent"] = parent
        new_parent_id = parent.get("page_id") or parent.get("database_id")
        if new_parent_id:
            self._children.setdefault(new_parent_id, []).append(page_id)
        page["last_edited_time"] = _now()
        self._maybe_save()
        return page

    # ── Blocks ───────────────────────────────────────────────

    def get_block(self, block_id: str) -> dict:
        # A page is also a block
        if block_id in self._blocks:
            return self._blocks[block_id]
        if block_id in self._pages:
            return self._pages[block_id]
        raise KeyError(f"Block not found: {block_id}")

    def get_block_children(
        self, block_id: str, start_cursor: str | None = None, page_size: int = 100
    ) -> dict:
        child_ids = self._children.get(block_id, [])
        children = []
        for cid in child_ids:
            if cid in self._blocks and not self._blocks[cid].get("archived", False):
                children.append(self._blocks[cid])
        return _paginate(children, start_cursor, page_size, "block")

    def append_block_children(
        self, block_id: str, children: list[dict], after: str | None = None
    ) -> dict:
        created = []
        insert_list = self._children.setdefault(block_id, [])

        # Find insertion index
        if after and after in insert_list:
            insert_idx = insert_list.index(after) + 1
        else:
            insert_idx = len(insert_list)

        for i, child_data in enumerate(children):
            child_id = _new_id()
            now = _now()
            block = {
                "object": "block",
                "id": child_id,
                "parent": {"block_id": block_id} if block_id in self._blocks else {"page_id": block_id},
                "created_time": now,
                "last_edited_time": now,
                "created_by": {"object": "user", "id": self._bot_id},
                "last_edited_by": {"object": "user", "id": self._bot_id},
                "archived": False,
                "in_trash": False,
                "has_children": False,
                "type": child_data.get("type", "paragraph"),
            }
            # Copy type-specific content
            block_type = block["type"]
            if block_type in child_data:
                block[block_type] = child_data[block_type]
            self._blocks[child_id] = block
            insert_list.insert(insert_idx + i, child_id)
            created.append(block)

        self._maybe_save()
        return {"object": "list", "results": created, "type": "block"}

    def update_block(self, block_id: str, archived: bool | None = None, **type_data: Any) -> dict:
        block = self.get_block(block_id)
        if block_id not in self._blocks:
            raise KeyError(f"Cannot update page as block: {block_id}")
        if archived is not None:
            block["archived"] = archived
        for key, value in type_data.items():
            if value is not None:
                block[key] = value
                if key != "archived":
                    block["type"] = key
        block["last_edited_time"] = _now()
        self._maybe_save()
        return block

    def delete_block(self, block_id: str) -> dict:
        block = self.get_block(block_id)
        if block_id not in self._blocks:
            raise KeyError(f"Cannot delete page as block: {block_id}")
        block["archived"] = True
        block["in_trash"] = True
        block["last_edited_time"] = _now()
        self._maybe_save()
        return block

    # ── Data Sources ─────────────────────────────────────────

    def create_data_source(
        self, parent: dict, properties: dict, title: list[dict] | None = None
    ) -> dict:
        ds_id = _new_id()
        db_id = _new_id()
        now = _now()
        data_source = {
            "object": "data_source",
            "id": ds_id,
            "created_time": now,
            "last_edited_time": now,
            "parent": parent,
            "title": title or [],
            "properties": properties,
            "archived": False,
            "in_trash": False,
        }
        database = {
            "object": "database",
            "id": db_id,
            "created_time": now,
            "last_edited_time": now,
            "parent": parent,
            "title": title or [],
            "properties": properties,
            "data_source_ids": [ds_id],
            "archived": False,
            "in_trash": False,
        }
        self._data_sources[ds_id] = data_source
        self._databases[db_id] = database
        self._children.setdefault(ds_id, [])
        self._maybe_save()
        return data_source

    def get_data_source(self, ds_id: str) -> dict:
        if ds_id not in self._data_sources:
            raise KeyError(f"Data source not found: {ds_id}")
        return self._data_sources[ds_id]

    def update_data_source(
        self,
        ds_id: str,
        title: list[dict] | None = None,
        description: list[dict] | None = None,
        properties: dict | None = None,
    ) -> dict:
        ds = self.get_data_source(ds_id)
        if title is not None:
            ds["title"] = title
        if description is not None:
            ds["description"] = description
        if properties is not None:
            ds["properties"].update(properties)
        ds["last_edited_time"] = _now()
        self._maybe_save()
        return ds

    def query_data_source(
        self,
        ds_id: str,
        filter: dict | None = None,
        sorts: list[dict] | None = None,
        start_cursor: str | None = None,
        page_size: int = 100,
    ) -> dict:
        self.get_data_source(ds_id)  # Validate exists
        child_ids = self._children.get(ds_id, [])
        pages = [self._pages[pid] for pid in child_ids if pid in self._pages]

        # Apply filter
        if filter:
            pages = [p for p in pages if _matches_filter(p, filter)]

        # Apply sorts
        if sorts:
            for sort in reversed(sorts):
                prop = sort.get("property", "")
                direction = sort.get("direction", "ascending")
                pages.sort(
                    key=lambda p: _sort_key(p, prop),
                    reverse=(direction == "descending"),
                )

        return _paginate(pages, start_cursor, page_size, "page")

    def get_database(self, db_id: str) -> dict:
        if db_id not in self._databases:
            raise KeyError(f"Database not found: {db_id}")
        return self._databases[db_id]

    def list_data_source_templates(self, ds_id: str) -> dict:
        self.get_data_source(ds_id)  # Validate exists
        return {"object": "list", "results": [], "type": "page", "has_more": False, "next_cursor": None}

    # ── Comments ─────────────────────────────────────────────

    def create_comment(
        self,
        parent: dict,
        rich_text: list[dict],
        discussion_id: str | None = None,
    ) -> dict:
        comment_id = _new_id()
        now = _now()
        comment = {
            "object": "comment",
            "id": comment_id,
            "parent": parent,
            "discussion_id": discussion_id or _new_id(),
            "created_time": now,
            "last_edited_time": now,
            "created_by": {"object": "user", "id": self._bot_id},
            "rich_text": rich_text,
        }
        self._comments[comment_id] = comment
        self._maybe_save()
        return comment

    def get_comments(
        self, block_id: str, start_cursor: str | None = None, page_size: int = 100
    ) -> dict:
        comments = [
            c for c in self._comments.values()
            if c.get("parent", {}).get("page_id") == block_id
            or c.get("parent", {}).get("block_id") == block_id
        ]
        return _paginate(comments, start_cursor, page_size, "comment")

    # ── Search ───────────────────────────────────────────────

    def search(
        self,
        query: str = "",
        filter: dict | None = None,
        sort: dict | None = None,
        start_cursor: str | None = None,
        page_size: int = 100,
    ) -> dict:
        results: list[dict] = []

        filter_value = (filter or {}).get("value", None)

        if filter_value != "data_source":
            for page in self._pages.values():
                if page.get("archived") or page.get("in_trash"):
                    continue
                title = _extract_title_text(page.get("properties", {}))
                if query.lower() in title.lower():
                    results.append(page)

        if filter_value != "page":
            for ds in self._data_sources.values():
                if ds.get("archived") or ds.get("in_trash"):
                    continue
                title = "".join(
                    part.get("text", {}).get("content", "") for part in ds.get("title", [])
                )
                if query.lower() in title.lower():
                    results.append(ds)

        if sort:
            direction = sort.get("direction", "descending")
            results.sort(
                key=lambda r: r.get("last_edited_time", ""),
                reverse=(direction == "descending"),
            )

        return _paginate(results, start_cursor, page_size, "page_or_database")


# ── Helpers ──────────────────────────────────────────────


def _paginate(
    items: list[dict], start_cursor: str | None, page_size: int, object_type: str
) -> dict:
    """Paginate a list of items, returning Notion-style list response."""
    start_idx = 0
    if start_cursor:
        for i, item in enumerate(items):
            if item.get("id") == start_cursor:
                start_idx = i + 1
                break

    page = items[start_idx : start_idx + page_size]
    has_more = start_idx + page_size < len(items)
    next_cursor = page[-1]["id"] if has_more and page else None

    return {
        "object": "list",
        "results": page,
        "has_more": has_more,
        "next_cursor": next_cursor,
        "type": object_type,
    }


def _matches_filter(page: dict, filter_def: dict) -> bool:
    """Check if a page matches a Notion-style filter."""
    # Compound filters
    if "and" in filter_def:
        return all(_matches_filter(page, f) for f in filter_def["and"])
    if "or" in filter_def:
        return any(_matches_filter(page, f) for f in filter_def["or"])

    # Property filter
    prop_name = filter_def.get("property")
    if not prop_name:
        return True

    props = page.get("properties", {})
    prop = props.get(prop_name, {})

    # Determine property type and value
    for prop_type in ("rich_text", "title", "number", "checkbox", "select", "multi_select", "date", "url", "email", "status"):
        if prop_type in filter_def:
            condition = filter_def[prop_type]
            prop_value = _extract_property_value(prop, prop_type)
            return _evaluate_condition(prop_value, condition, prop_type)

    return True


def _extract_property_value(prop: dict, prop_type: str) -> Any:
    """Extract the actual value from a Notion property object."""
    if prop_type in ("rich_text", "title"):
        parts = prop.get(prop_type, [])
        return "".join(part.get("text", {}).get("content", "") for part in parts)
    elif prop_type == "number":
        return prop.get("number")
    elif prop_type == "checkbox":
        return prop.get("checkbox", False)
    elif prop_type == "select":
        sel = prop.get("select")
        return sel.get("name") if sel else None
    elif prop_type == "multi_select":
        return [s.get("name") for s in prop.get("multi_select", [])]
    elif prop_type == "date":
        d = prop.get("date")
        return d.get("start") if d else None
    elif prop_type in ("url", "email"):
        return prop.get(prop_type)
    elif prop_type == "status":
        s = prop.get("status")
        return s.get("name") if s else None
    return None


def _evaluate_condition(value: Any, condition: dict, prop_type: str) -> bool:
    """Evaluate a single filter condition against a value."""
    if "equals" in condition:
        return value == condition["equals"]
    if "does_not_equal" in condition:
        return value != condition["does_not_equal"]
    if "contains" in condition:
        if isinstance(value, str):
            return condition["contains"] in value
        if isinstance(value, list):
            return condition["contains"] in value
        return False
    if "does_not_contain" in condition:
        if isinstance(value, str):
            return condition["does_not_contain"] not in value
        if isinstance(value, list):
            return condition["does_not_contain"] not in value
        return True
    if "greater_than" in condition:
        return value is not None and value > condition["greater_than"]
    if "less_than" in condition:
        return value is not None and value < condition["less_than"]
    if "greater_than_or_equal_to" in condition:
        return value is not None and value >= condition["greater_than_or_equal_to"]
    if "less_than_or_equal_to" in condition:
        return value is not None and value <= condition["less_than_or_equal_to"]
    if "is_empty" in condition:
        if condition["is_empty"]:
            return value is None or value == "" or value == []
        return value is not None and value != "" and value != []
    if "is_not_empty" in condition:
        if condition["is_not_empty"]:
            return value is not None and value != "" and value != []
        return value is None or value == "" or value == []
    return True


def _sort_key(page: dict, prop_name: str) -> Any:
    """Extract a sortable value from a page property."""
    props = page.get("properties", {})
    prop = props.get(prop_name, {})
    for prop_type in ("title", "rich_text", "number", "checkbox", "select", "date", "url", "email", "status"):
        if prop_type in prop:
            val = _extract_property_value(prop, prop_type)
            if val is None:
                return ""
            return val
    return ""
```

**Step 4: Run tests to verify they pass**

Run: `cd /Users/andymini/ai/ai-mock-notion && uv run pytest tests/test_store.py -v`
Expected: All tests PASS

**Step 5: Commit**

```bash
git add src/mock_notion/store.py tests/test_store.py
git commit -m "feat: add NotionStore with page, block, user, and search CRUD"
```

---

### Task 3: Store — Data Sources, Comments, and Persistence Tests

**Files:**
- Modify: `tests/test_store.py` (add new test classes)

**Step 1: Write failing tests**

Append to `tests/test_store.py`:

```python
class TestStoreDataSources:
    def setup_method(self):
        self.store = NotionStore()

    def test_create_data_source(self):
        ds = self.store.create_data_source(
            parent={"page_id": "some-page"},
            properties={
                "Name": {"title": {}},
                "Status": {"select": {"options": [{"name": "Done"}, {"name": "In Progress"}]}},
            },
            title=[{"type": "text", "text": {"content": "Tasks"}}],
        )
        assert ds["object"] == "data_source"
        assert "id" in ds
        assert ds["title"][0]["text"]["content"] == "Tasks"

    def test_query_data_source_returns_pages(self):
        ds = self.store.create_data_source(
            parent={"page_id": "root"},
            properties={"Name": {"title": {}}, "Priority": {"number": {}}},
        )
        self.store.create_page(
            parent={"database_id": ds["id"]},
            properties={
                "Name": {"title": [{"type": "text", "text": {"content": "Task 1"}}]},
                "Priority": {"number": 1},
            },
        )
        self.store.create_page(
            parent={"database_id": ds["id"]},
            properties={
                "Name": {"title": [{"type": "text", "text": {"content": "Task 2"}}]},
                "Priority": {"number": 5},
            },
        )
        result = self.store.query_data_source(ds["id"])
        assert len(result["results"]) == 2

    def test_query_data_source_with_filter(self):
        ds = self.store.create_data_source(
            parent={"page_id": "root"},
            properties={"Name": {"title": {}}, "Priority": {"number": {}}},
        )
        self.store.create_page(
            parent={"database_id": ds["id"]},
            properties={
                "Name": {"title": [{"type": "text", "text": {"content": "Low"}}]},
                "Priority": {"number": 1},
            },
        )
        self.store.create_page(
            parent={"database_id": ds["id"]},
            properties={
                "Name": {"title": [{"type": "text", "text": {"content": "High"}}]},
                "Priority": {"number": 10},
            },
        )
        result = self.store.query_data_source(
            ds["id"],
            filter={"property": "Priority", "number": {"greater_than": 5}},
        )
        assert len(result["results"]) == 1
        assert result["results"][0]["properties"]["Name"]["title"][0]["text"]["content"] == "High"

    def test_query_data_source_with_sort(self):
        ds = self.store.create_data_source(
            parent={"page_id": "root"},
            properties={"Name": {"title": {}}, "Priority": {"number": {}}},
        )
        self.store.create_page(
            parent={"database_id": ds["id"]},
            properties={
                "Name": {"title": [{"type": "text", "text": {"content": "Low"}}]},
                "Priority": {"number": 1},
            },
        )
        self.store.create_page(
            parent={"database_id": ds["id"]},
            properties={
                "Name": {"title": [{"type": "text", "text": {"content": "High"}}]},
                "Priority": {"number": 10},
            },
        )
        result = self.store.query_data_source(
            ds["id"],
            sorts=[{"property": "Priority", "direction": "descending"}],
        )
        assert result["results"][0]["properties"]["Priority"]["number"] == 10


class TestStoreComments:
    def setup_method(self):
        self.store = NotionStore()

    def test_create_and_get_comment(self):
        page = self.store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Test"}}]}},
        )
        comment = self.store.create_comment(
            parent={"page_id": page["id"]},
            rich_text=[{"type": "text", "text": {"content": "Nice page!"}}],
        )
        assert comment["object"] == "comment"
        comments = self.store.get_comments(page["id"])
        assert len(comments["results"]) == 1
        assert comments["results"][0]["rich_text"][0]["text"]["content"] == "Nice page!"


class TestStorePersistence:
    def test_save_and_load(self, tmp_path):
        store1 = NotionStore()
        store1.set_persist_path(tmp_path / "state.json")
        store1.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Persisted"}}]}},
        )

        store2 = NotionStore()
        store2.set_persist_path(tmp_path / "state.json")
        store2.load()

        pages = list(store2._pages.values())
        assert len(pages) == 1
        assert pages[0]["properties"]["title"]["title"][0]["text"]["content"] == "Persisted"
```

**Step 2: Run tests**

Run: `cd /Users/andymini/ai/ai-mock-notion && uv run pytest tests/test_store.py -v`
Expected: All tests PASS (store already implements these)

**Step 3: Commit**

```bash
git add tests/test_store.py
git commit -m "test: add data source, comment, and persistence tests"
```

---

### Task 4: MCP Server — Tool Registration (Users + Search)

**Files:**
- Create: `src/mock_notion/server.py`
- Create: `tests/test_server.py`

**Step 1: Write failing tests for user and search tools**

```python
# tests/test_server.py
import pytest


@pytest.fixture
def store():
    from mock_notion.store import NotionStore
    return NotionStore()


@pytest.fixture
def server(store):
    from mock_notion.server import create_server
    return create_server(store)


class TestUserTools:
    @pytest.mark.asyncio
    async def test_get_self(self, server):
        from mcp.types import CallToolResult
        result = await server.call_tool("API-get-self", {})
        assert result is not None

    @pytest.mark.asyncio
    async def test_get_users(self, server):
        result = await server.call_tool("API-get-users", {})
        assert result is not None


class TestSearchTool:
    @pytest.mark.asyncio
    async def test_post_search(self, server, store):
        store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Meeting Notes"}}]}},
        )
        result = await server.call_tool("API-post-search", {"query": "Meeting"})
        assert result is not None
```

**Step 2: Run tests to verify they fail**

Run: `cd /Users/andymini/ai/ai-mock-notion && uv run pytest tests/test_server.py -v`
Expected: FAIL — `ImportError: cannot import name 'create_server'`

**Step 3: Implement server.py with user + search tools**

```python
# src/mock_notion/server.py
"""MCP server with Notion-compatible tools."""

from __future__ import annotations

import argparse
import json
import sys
from contextlib import asynccontextmanager
from typing import Any

from mcp.server.fastmcp import FastMCP

from mock_notion.store import NotionStore

# Global store instance (set during lifespan or create_server)
_store: NotionStore | None = None


def _error_response(message: str) -> str:
    return json.dumps({"object": "error", "status": 404, "message": message})


def _json_result(data: Any) -> str:
    return json.dumps(data)


def create_server(store: NotionStore | None = None) -> FastMCP:
    """Create an MCP server with all Notion tools.

    Args:
        store: Optional pre-configured store. If None, creates a new one.
    """
    global _store
    _store = store or NotionStore()

    server = FastMCP("mock-notion", json_response=True)

    # ── Users ────────────────────────────────────────────

    @server.tool(name="API-get-self", description="Retrieve your token's bot user")
    def get_self() -> str:
        return _json_result(_store.get_self())

    @server.tool(name="API-get-user", description="Retrieve a user by ID")
    def get_user(user_id: str) -> str:
        try:
            return _json_result(_store.get_user(user_id))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-get-users", description="List all users")
    def get_users(start_cursor: str | None = None, page_size: int = 100) -> str:
        return _json_result(_store.get_users(start_cursor, page_size))

    # ── Search ───────────────────────────────────────────

    @server.tool(name="API-post-search", description="Search by title across pages and data sources")
    def post_search(
        query: str = "",
        filter: dict | None = None,
        sort: dict | None = None,
        start_cursor: str | None = None,
        page_size: int = 100,
    ) -> str:
        return _json_result(_store.search(query, filter, sort, start_cursor, page_size))

    # ── Pages ────────────────────────────────────────────

    @server.tool(name="API-retrieve-a-page", description="Retrieve a page by ID")
    def retrieve_page(page_id: str) -> str:
        try:
            return _json_result(_store.get_page(page_id))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-post-page", description="Create a page")
    def post_page(
        parent: dict,
        properties: dict,
        children: list[dict] | None = None,
        icon: dict | None = None,
        cover: dict | None = None,
    ) -> str:
        return _json_result(_store.create_page(parent, properties, children, icon, cover))

    @server.tool(name="API-patch-page", description="Update page properties")
    def patch_page(
        page_id: str,
        properties: dict | None = None,
        archived: bool | None = None,
        in_trash: bool | None = None,
        icon: dict | None = None,
        cover: dict | None = None,
    ) -> str:
        try:
            return _json_result(_store.update_page(page_id, properties, archived, in_trash, icon, cover))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-retrieve-a-page-property", description="Retrieve a specific page property item")
    def retrieve_page_property(page_id: str, property_id: str) -> str:
        try:
            return _json_result(_store.get_page_property(page_id, property_id))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-move-page", description="Move a page to a different parent")
    def move_page(page_id: str, parent: dict) -> str:
        try:
            return _json_result(_store.move_page(page_id, parent))
        except KeyError as e:
            return _error_response(str(e))

    # ── Blocks ───────────────────────────────────────────

    @server.tool(name="API-retrieve-a-block", description="Retrieve a block by ID")
    def retrieve_block(block_id: str) -> str:
        try:
            return _json_result(_store.get_block(block_id))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-get-block-children", description="Retrieve block children")
    def get_block_children(
        block_id: str, start_cursor: str | None = None, page_size: int = 100
    ) -> str:
        return _json_result(_store.get_block_children(block_id, start_cursor, page_size))

    @server.tool(name="API-patch-block-children", description="Append block children")
    def patch_block_children(
        block_id: str, children: list[dict], after: str | None = None
    ) -> str:
        return _json_result(_store.append_block_children(block_id, children, after))

    @server.tool(name="API-update-a-block", description="Update a block")
    def update_block(block_id: str, archived: bool | None = None, **kwargs: Any) -> str:
        try:
            return _json_result(_store.update_block(block_id, archived, **kwargs))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-delete-a-block", description="Delete a block (move to trash)")
    def delete_block(block_id: str) -> str:
        try:
            return _json_result(_store.delete_block(block_id))
        except KeyError as e:
            return _error_response(str(e))

    # ── Data Sources ─────────────────────────────────────

    @server.tool(name="API-retrieve-a-data-source", description="Retrieve data source metadata and schema")
    def retrieve_data_source(data_source_id: str) -> str:
        try:
            return _json_result(_store.get_data_source(data_source_id))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-create-a-data-source", description="Create a new data source (database)")
    def create_data_source(
        parent: dict, properties: dict, title: list[dict] | None = None
    ) -> str:
        return _json_result(_store.create_data_source(parent, properties, title))

    @server.tool(name="API-update-a-data-source", description="Update a data source")
    def update_data_source(
        data_source_id: str,
        title: list[dict] | None = None,
        description: list[dict] | None = None,
        properties: dict | None = None,
    ) -> str:
        try:
            return _json_result(_store.update_data_source(data_source_id, title, description, properties))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-query-data-source", description="Query a data source with filters and sorts")
    def query_data_source(
        data_source_id: str,
        filter: dict | None = None,
        sorts: list[dict] | None = None,
        start_cursor: str | None = None,
        page_size: int = 100,
    ) -> str:
        try:
            return _json_result(_store.query_data_source(data_source_id, filter, sorts, start_cursor, page_size))
        except KeyError as e:
            return _error_response(str(e))

    # ── Databases ────────────────────────────────────────

    @server.tool(name="API-retrieve-a-database", description="Retrieve database metadata")
    def retrieve_database(database_id: str) -> str:
        try:
            return _json_result(_store.get_database(database_id))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-list-data-source-templates", description="List data source templates")
    def list_data_source_templates(data_source_id: str) -> str:
        try:
            return _json_result(_store.list_data_source_templates(data_source_id))
        except KeyError as e:
            return _error_response(str(e))

    # ── Comments ─────────────────────────────────────────

    @server.tool(name="API-retrieve-a-comment", description="Retrieve comments for a block or page")
    def retrieve_comments(block_id: str, start_cursor: str | None = None, page_size: int = 100) -> str:
        return _json_result(_store.get_comments(block_id, start_cursor, page_size))

    @server.tool(name="API-create-a-comment", description="Create a comment on a page or block")
    def create_comment(
        parent: dict, rich_text: list[dict], discussion_id: str | None = None
    ) -> str:
        return _json_result(_store.create_comment(parent, rich_text, discussion_id))

    return server


# Default server instance for `python -m mock_notion`
mcp = create_server()
```

Note: The `call_tool` method on FastMCP is internal. We'll adjust the test approach to test via the store directly + verify tool registration. Update `tests/test_server.py`:

```python
# tests/test_server.py
import json
import pytest
from mock_notion.store import NotionStore
from mock_notion.server import create_server


@pytest.fixture
def store():
    return NotionStore()


@pytest.fixture
def server(store):
    return create_server(store)


class TestToolRegistration:
    def test_all_22_tools_registered(self, server):
        """Verify all 22 API-* tools are registered."""
        # Access the internal tool registry
        tools = server._tool_manager._tools
        expected_tools = [
            "API-get-self", "API-get-user", "API-get-users",
            "API-post-search",
            "API-retrieve-a-page", "API-post-page", "API-patch-page",
            "API-retrieve-a-page-property", "API-move-page",
            "API-retrieve-a-block", "API-get-block-children",
            "API-patch-block-children", "API-update-a-block", "API-delete-a-block",
            "API-retrieve-a-data-source", "API-create-a-data-source",
            "API-update-a-data-source", "API-query-data-source",
            "API-retrieve-a-database", "API-list-data-source-templates",
            "API-retrieve-a-comment", "API-create-a-comment",
        ]
        registered = set(tools.keys())
        for tool_name in expected_tools:
            assert tool_name in registered, f"Missing tool: {tool_name}"
        assert len(registered) == 22


class TestToolExecution:
    @pytest.mark.asyncio
    async def test_get_self_returns_bot(self, server, store):
        """Test API-get-self returns the bot user."""
        from mcp.types import CallToolRequest
        # Use the run_tool method directly
        result = await server._tool_manager.call_tool("API-get-self", {})
        data = json.loads(result[0].text)
        assert data["type"] == "bot"

    @pytest.mark.asyncio
    async def test_post_page_and_retrieve(self, server, store):
        """Test creating and retrieving a page through MCP tools."""
        # Create page
        create_result = await server._tool_manager.call_tool("API-post-page", {
            "parent": {"page_id": "root"},
            "properties": {"title": {"title": [{"type": "text", "text": {"content": "MCP Test"}}]}},
        })
        page = json.loads(create_result[0].text)
        assert page["object"] == "page"

        # Retrieve page
        get_result = await server._tool_manager.call_tool("API-retrieve-a-page", {
            "page_id": page["id"],
        })
        retrieved = json.loads(get_result[0].text)
        assert retrieved["id"] == page["id"]

    @pytest.mark.asyncio
    async def test_search_finds_page(self, server, store):
        store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Meeting Notes"}}]}},
        )
        result = await server._tool_manager.call_tool("API-post-search", {"query": "Meeting"})
        data = json.loads(result[0].text)
        assert len(data["results"]) == 1
```

**Step 4: Run tests**

Run: `cd /Users/andymini/ai/ai-mock-notion && uv run pytest tests/test_server.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/mock_notion/server.py tests/test_server.py
git commit -m "feat: add MCP server with all 22 Notion API tools"
```

---

### Task 5: Entry Point and __main__

**Files:**
- Modify: `src/mock_notion/__main__.py`

**Step 1: Implement the entry point with CLI args**

```python
# src/mock_notion/__main__.py
"""Entry point: python -m mock_notion"""

import argparse
import sys

from mock_notion.store import NotionStore
from mock_notion.server import create_server


def main():
    parser = argparse.ArgumentParser(description="Mock Notion MCP Server")
    parser.add_argument(
        "--persist",
        type=str,
        default=None,
        help="Path to JSON file for state persistence",
    )
    parser.add_argument(
        "--seed",
        type=str,
        default=None,
        help="Path to JSON file with seed data",
    )
    args = parser.parse_args()

    store = NotionStore()

    if args.persist:
        store.set_persist_path(args.persist)
        store.load()

    if args.seed:
        store.load_seed(args.seed)

    server = create_server(store)
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
```

**Step 2: Test it starts without error**

Run: `cd /Users/andymini/ai/ai-mock-notion && echo '{}' | timeout 2 uv run python -m mock_notion 2>&1 || true`
Expected: Starts and either waits for stdio input or exits cleanly

**Step 3: Commit**

```bash
git add src/mock_notion/__main__.py
git commit -m "feat: add CLI entry point with --persist and --seed flags"
```

---

### Task 6: Integration Test — Full MCP Client Round-Trip

**Files:**
- Create: `tests/test_integration.py`

**Step 1: Write integration test**

```python
# tests/test_integration.py
"""Integration test: run the server as a subprocess and talk to it via MCP client."""

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import json


@pytest.mark.asyncio
async def test_full_round_trip():
    """Create a page, add blocks, search for it — all via MCP protocol."""
    server_params = StdioServerParameters(
        command="uv",
        args=["run", "python", "-m", "mock_notion"],
    )
    async with stdio_client(server_params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()

            # List tools — should be 22
            tools = await session.list_tools()
            tool_names = [t.name for t in tools.tools]
            assert len(tool_names) == 22
            assert "API-get-self" in tool_names
            assert "API-post-page" in tool_names

            # Create a page
            result = await session.call_tool("API-post-page", {
                "parent": {"page_id": "root"},
                "properties": {"title": {"title": [{"type": "text", "text": {"content": "Integration Test"}}]}},
            })
            page = json.loads(result.content[0].text)
            assert page["object"] == "page"
            page_id = page["id"]

            # Add blocks
            await session.call_tool("API-patch-block-children", {
                "block_id": page_id,
                "children": [
                    {"type": "paragraph", "paragraph": {"rich_text": [{"type": "text", "text": {"content": "Hello from integration test"}}]}},
                ],
            })

            # Get block children
            result = await session.call_tool("API-get-block-children", {
                "block_id": page_id,
            })
            children = json.loads(result.content[0].text)
            assert len(children["results"]) == 1

            # Search
            result = await session.call_tool("API-post-search", {"query": "Integration"})
            search = json.loads(result.content[0].text)
            assert len(search["results"]) == 1
```

**Step 2: Run integration test**

Run: `cd /Users/andymini/ai/ai-mock-notion && uv run pytest tests/test_integration.py -v --timeout=30`
Expected: PASS

**Step 3: Commit**

```bash
git add tests/test_integration.py
git commit -m "test: add full MCP client integration test"
```

---

### Task 7: Polish — README, Cleanup, Final Verification

**Files:**
- Create: `README.md`

**Step 1: Create README**

```markdown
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
| API-query-data-source | Query with filters |
| API-retrieve-a-database | Get database |
| API-list-data-source-templates | List templates |
| API-retrieve-a-comment | Get comments |
| API-create-a-comment | Create comment |

## Development

```bash
uv sync --dev
uv run pytest -v
```
```

**Step 2: Run all tests**

Run: `cd /Users/andymini/ai/ai-mock-notion && uv run pytest -v`
Expected: All tests PASS

**Step 3: Commit**

```bash
git add README.md
git commit -m "docs: add README with usage instructions"
```
