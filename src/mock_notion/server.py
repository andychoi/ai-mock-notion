"""MCP server wrapping NotionStore with 22 API tools."""

from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import FastMCP

from mock_notion.store import NotionStore


def _error_response(message: str, status: int = 404) -> str:
    return json.dumps({"object": "error", "status": status, "message": message})


def create_server(store: NotionStore | None = None) -> FastMCP:
    """Create a FastMCP server with all 22 Notion API tools.

    Args:
        store: Optional NotionStore instance. Creates a new one if not provided.

    Returns:
        Configured FastMCP server instance.
    """
    if store is None:
        store = NotionStore()

    server = FastMCP("mock-notion", json_response=True)

    # ── Users ────────────────────────────────────────────────

    @server.tool(name="API-get-self")
    def get_self() -> str:
        """Get the bot user."""
        return json.dumps(store.get_self())

    @server.tool(name="API-get-user")
    def get_user(user_id: str) -> str:
        """Get a user by ID."""
        try:
            return json.dumps(store.get_user(user_id))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-get-users")
    def get_users(
        start_cursor: str | None = None, page_size: int = 100
    ) -> str:
        """List all users."""
        return json.dumps(store.get_users(start_cursor=start_cursor, page_size=page_size))

    # ── Search ───────────────────────────────────────────────

    @server.tool(name="API-post-search")
    def post_search(
        query: str = "",
        filter: dict | None = None,
        sort: dict | None = None,
        start_cursor: str | None = None,
        page_size: int = 100,
    ) -> str:
        """Search pages and data sources."""
        return json.dumps(
            store.search(
                query=query,
                filter=filter,
                sort=sort,
                start_cursor=start_cursor,
                page_size=page_size,
            )
        )

    # ── Pages ────────────────────────────────────────────────

    @server.tool(name="API-retrieve-a-page")
    def retrieve_a_page(page_id: str) -> str:
        """Retrieve a page by ID."""
        try:
            return json.dumps(store.get_page(page_id))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-post-page")
    def post_page(
        parent: dict,
        properties: dict,
        children: list[dict] | None = None,
        icon: dict | None = None,
        cover: dict | None = None,
    ) -> str:
        """Create a new page."""
        return json.dumps(
            store.create_page(
                parent=parent,
                properties=properties,
                children=children,
                icon=icon,
                cover=cover,
            )
        )

    @server.tool(name="API-patch-page")
    def patch_page(
        page_id: str,
        properties: dict | None = None,
        archived: bool | None = None,
        in_trash: bool | None = None,
        icon: dict | None = None,
        cover: dict | None = None,
    ) -> str:
        """Update a page."""
        try:
            return json.dumps(
                store.update_page(
                    page_id=page_id,
                    properties=properties,
                    archived=archived,
                    in_trash=in_trash,
                    icon=icon,
                    cover=cover,
                )
            )
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-retrieve-a-page-property")
    def retrieve_a_page_property(page_id: str, property_id: str) -> str:
        """Retrieve a specific property from a page."""
        try:
            return json.dumps(store.get_page_property(page_id, property_id))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-move-page")
    def move_page(page_id: str, parent: dict) -> str:
        """Move a page to a new parent."""
        try:
            return json.dumps(store.move_page(page_id=page_id, parent=parent))
        except KeyError as e:
            return _error_response(str(e))

    # ── Blocks ───────────────────────────────────────────────

    @server.tool(name="API-retrieve-a-block")
    def retrieve_a_block(block_id: str) -> str:
        """Retrieve a block by ID."""
        try:
            return json.dumps(store.get_block(block_id))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-get-block-children")
    def get_block_children(
        block_id: str, start_cursor: str | None = None, page_size: int = 100
    ) -> str:
        """Get children of a block."""
        return json.dumps(
            store.get_block_children(
                block_id=block_id,
                start_cursor=start_cursor,
                page_size=page_size,
            )
        )

    @server.tool(name="API-patch-block-children")
    def patch_block_children(
        block_id: str, children: list[dict], after: str | None = None
    ) -> str:
        """Append children to a block."""
        return json.dumps(
            store.append_block_children(
                block_id=block_id, children=children, after=after
            )
        )

    @server.tool(name="API-update-a-block")
    def update_a_block(
        block_id: str,
        archived: bool | None = None,
        paragraph: dict | None = None,
        heading_1: dict | None = None,
        heading_2: dict | None = None,
        heading_3: dict | None = None,
        bulleted_list_item: dict | None = None,
        numbered_list_item: dict | None = None,
        to_do: dict | None = None,
        toggle: dict | None = None,
        code: dict | None = None,
        quote: dict | None = None,
        callout: dict | None = None,
    ) -> str:
        """Update a block."""
        try:
            kwargs: dict[str, Any] = {}
            if archived is not None:
                kwargs["archived"] = archived
            # Collect whichever block type was provided
            for block_type_name, block_type_val in [
                ("paragraph", paragraph), ("heading_1", heading_1),
                ("heading_2", heading_2), ("heading_3", heading_3),
                ("bulleted_list_item", bulleted_list_item),
                ("numbered_list_item", numbered_list_item),
                ("to_do", to_do), ("toggle", toggle),
                ("code", code), ("quote", quote), ("callout", callout),
            ]:
                if block_type_val is not None:
                    kwargs[block_type_name] = block_type_val
            return json.dumps(store.update_block(block_id, **kwargs))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-delete-a-block")
    def delete_a_block(block_id: str) -> str:
        """Delete a block."""
        try:
            return json.dumps(store.delete_block(block_id))
        except KeyError as e:
            return _error_response(str(e))

    # ── Data Sources ─────────────────────────────────────────

    @server.tool(name="API-retrieve-a-data-source")
    def retrieve_a_data_source(data_source_id: str) -> str:
        """Retrieve a data source by ID."""
        try:
            return json.dumps(store.get_data_source(data_source_id))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-create-a-data-source")
    def create_a_data_source(
        parent: dict, properties: dict, title: list[dict] | None = None
    ) -> str:
        """Create a new data source."""
        return json.dumps(
            store.create_data_source(
                parent=parent, properties=properties, title=title
            )
        )

    @server.tool(name="API-update-a-data-source")
    def update_a_data_source(
        data_source_id: str,
        title: list[dict] | None = None,
        description: list[dict] | None = None,
        properties: dict | None = None,
    ) -> str:
        """Update a data source."""
        try:
            return json.dumps(
                store.update_data_source(
                    ds_id=data_source_id,
                    title=title,
                    description=description,
                    properties=properties,
                )
            )
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-query-data-source")
    def query_data_source(
        data_source_id: str,
        filter: dict | None = None,
        sorts: list[dict] | None = None,
        start_cursor: str | None = None,
        page_size: int = 100,
    ) -> str:
        """Query a data source."""
        try:
            return json.dumps(
                store.query_data_source(
                    ds_id=data_source_id,
                    filter=filter,
                    sorts=sorts,
                    start_cursor=start_cursor,
                    page_size=page_size,
                )
            )
        except KeyError as e:
            return _error_response(str(e))

    # ── Databases ────────────────────────────────────────────

    @server.tool(name="API-retrieve-a-database")
    def retrieve_a_database(database_id: str) -> str:
        """Retrieve a database by ID."""
        try:
            return json.dumps(store.get_database(database_id))
        except KeyError as e:
            return _error_response(str(e))

    @server.tool(name="API-list-data-source-templates")
    def list_data_source_templates(data_source_id: str) -> str:
        """List templates for a data source."""
        try:
            return json.dumps(store.list_data_source_templates(data_source_id))
        except KeyError as e:
            return _error_response(str(e))

    # ── Comments ─────────────────────────────────────────────

    @server.tool(name="API-retrieve-a-comment")
    def retrieve_a_comment(
        block_id: str, start_cursor: str | None = None, page_size: int = 100
    ) -> str:
        """Retrieve comments for a block or page."""
        return json.dumps(
            store.get_comments(
                block_id=block_id,
                start_cursor=start_cursor,
                page_size=page_size,
            )
        )

    @server.tool(name="API-create-a-comment")
    def create_a_comment(
        parent: dict, rich_text: list[dict], discussion_id: str | None = None
    ) -> str:
        """Create a comment."""
        return json.dumps(
            store.create_comment(
                parent=parent,
                rich_text=rich_text,
                discussion_id=discussion_id,
            )
        )

    return server
