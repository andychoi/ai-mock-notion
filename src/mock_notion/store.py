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
        for db in data.get("databases", []):
            if "id" not in db:
                db["id"] = _new_id()
            self._databases[db["id"]] = db
        for comment in data.get("comments", []):
            if "id" not in comment:
                comment["id"] = _new_id()
            self._comments[comment["id"]] = comment
        for user in data.get("users", []):
            if "id" not in user:
                user["id"] = _new_id()
            self._users[user["id"]] = user
        for parent_id, child_ids in data.get("children", {}).items():
            self._children[parent_id] = child_ids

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

        if "database_id" in parent:
            ds_id = parent["database_id"]
            self._children.setdefault(ds_id, []).append(page_id)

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
        for name, val in props.items():
            if val.get("id") == property_id:
                return val
        raise KeyError(f"Property not found: {property_id}")

    def move_page(self, page_id: str, parent: dict) -> dict:
        page = self.get_page(page_id)
        old_parent = page.get("parent", {})
        old_parent_id = old_parent.get("page_id") or old_parent.get("database_id")
        if old_parent_id and old_parent_id in self._children:
            children = self._children[old_parent_id]
            if page_id in children:
                children.remove(page_id)
        page["parent"] = parent
        new_parent_id = parent.get("page_id") or parent.get("database_id")
        if new_parent_id:
            self._children.setdefault(new_parent_id, []).append(page_id)
        page["last_edited_time"] = _now()
        self._maybe_save()
        return page

    # ── Blocks ───────────────────────────────────────────────

    def get_block(self, block_id: str) -> dict:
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
        self.get_data_source(ds_id)
        child_ids = self._children.get(ds_id, [])
        pages = [self._pages[pid] for pid in child_ids if pid in self._pages]

        if filter:
            pages = [p for p in pages if _matches_filter(p, filter)]

        if sorts:
            for sort in reversed(sorts):
                prop = sort.get("property", "")
                direction = sort.get("direction", "ascending")
                pages.sort(
                    key=lambda p, _prop=prop: _sort_key(p, _prop),
                    reverse=(direction == "descending"),
                )

        return _paginate(pages, start_cursor, page_size, "page")

    def get_database(self, db_id: str) -> dict:
        if db_id not in self._databases:
            raise KeyError(f"Database not found: {db_id}")
        return self._databases[db_id]

    def list_data_source_templates(self, ds_id: str) -> dict:
        self.get_data_source(ds_id)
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
    if "and" in filter_def:
        return all(_matches_filter(page, f) for f in filter_def["and"])
    if "or" in filter_def:
        return any(_matches_filter(page, f) for f in filter_def["or"])

    prop_name = filter_def.get("property")
    if not prop_name:
        return True

    props = page.get("properties", {})
    prop = props.get(prop_name, {})

    for prop_type in ("rich_text", "title", "number", "checkbox", "select", "multi_select", "date", "url", "email", "status"):
        if prop_type in filter_def:
            condition = filter_def[prop_type]
            prop_value = _extract_property_value(prop, prop_type)
            return _evaluate_condition(prop_value, condition, prop_type)

    return True


def _extract_property_value(prop: dict, prop_type: str) -> Any:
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
    props = page.get("properties", {})
    prop = props.get(prop_name, {})
    for prop_type in ("title", "rich_text", "number", "checkbox", "select", "date", "url", "email", "status"):
        if prop_type in prop:
            val = _extract_property_value(prop, prop_type)
            if val is None:
                return ""
            return val
    return ""
