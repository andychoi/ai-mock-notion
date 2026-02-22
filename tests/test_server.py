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
        result = await server._tool_manager.call_tool("API-get-self", {})
        data = json.loads(result)
        assert data["type"] == "bot"

    @pytest.mark.asyncio
    async def test_post_page_and_retrieve(self, server, store):
        create_result = await server._tool_manager.call_tool("API-post-page", {
            "parent": {"page_id": "root"},
            "properties": {"title": {"title": [{"type": "text", "text": {"content": "MCP Test"}}]}},
        })
        page = json.loads(create_result)
        assert page["object"] == "page"

        get_result = await server._tool_manager.call_tool("API-retrieve-a-page", {
            "page_id": page["id"],
        })
        retrieved = json.loads(get_result)
        assert retrieved["id"] == page["id"]

    @pytest.mark.asyncio
    async def test_search_finds_page(self, server, store):
        store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Meeting Notes"}}]}},
        )
        result = await server._tool_manager.call_tool("API-post-search", {"query": "Meeting"})
        data = json.loads(result)
        assert len(data["results"]) == 1

    @pytest.mark.asyncio
    async def test_get_user(self, server, store):
        bot = store.get_self()
        result = await server._tool_manager.call_tool("API-get-user", {"user_id": bot["id"]})
        data = json.loads(result)
        assert data["type"] == "bot"

    @pytest.mark.asyncio
    async def test_get_users(self, server, store):
        result = await server._tool_manager.call_tool("API-get-users", {})
        data = json.loads(result)
        assert len(data["results"]) >= 1

    @pytest.mark.asyncio
    async def test_patch_page(self, server, store):
        page = store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Old"}}]}},
        )
        result = await server._tool_manager.call_tool("API-patch-page", {
            "page_id": page["id"],
            "properties": {"title": {"title": [{"type": "text", "text": {"content": "New"}}]}},
        })
        data = json.loads(result)
        assert data["properties"]["title"]["title"][0]["text"]["content"] == "New"

    @pytest.mark.asyncio
    async def test_retrieve_page_property(self, server, store):
        page = store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Test"}}]}},
        )
        result = await server._tool_manager.call_tool("API-retrieve-a-page-property", {
            "page_id": page["id"],
            "property_id": "title",
        })
        data = json.loads(result)
        assert "title" in data

    @pytest.mark.asyncio
    async def test_move_page(self, server, store):
        page = store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Movable"}}]}},
        )
        result = await server._tool_manager.call_tool("API-move-page", {
            "page_id": page["id"],
            "parent": {"page_id": "new-parent"},
        })
        data = json.loads(result)
        assert data["parent"]["page_id"] == "new-parent"

    @pytest.mark.asyncio
    async def test_block_operations(self, server, store):
        page = store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Blocks"}}]}},
        )
        # Append children
        append_result = await server._tool_manager.call_tool("API-patch-block-children", {
            "block_id": page["id"],
            "children": [
                {"type": "paragraph", "paragraph": {"rich_text": [{"type": "text", "text": {"content": "Hello"}}]}},
            ],
        })
        blocks = json.loads(append_result)
        block_id = blocks["results"][0]["id"]

        # Retrieve block
        get_result = await server._tool_manager.call_tool("API-retrieve-a-block", {
            "block_id": block_id,
        })
        block = json.loads(get_result)
        assert block["type"] == "paragraph"

        # Get children
        children_result = await server._tool_manager.call_tool("API-get-block-children", {
            "block_id": page["id"],
        })
        children = json.loads(children_result)
        assert len(children["results"]) == 1

        # Update block
        update_result = await server._tool_manager.call_tool("API-update-a-block", {
            "block_id": block_id,
            "paragraph": {"rich_text": [{"type": "text", "text": {"content": "Updated"}}]},
        })
        updated = json.loads(update_result)
        assert updated["paragraph"]["rich_text"][0]["text"]["content"] == "Updated"

        # Delete block
        delete_result = await server._tool_manager.call_tool("API-delete-a-block", {
            "block_id": block_id,
        })
        deleted = json.loads(delete_result)
        assert deleted["archived"] is True

    @pytest.mark.asyncio
    async def test_data_source_operations(self, server, store):
        # Create data source
        create_result = await server._tool_manager.call_tool("API-create-a-data-source", {
            "parent": {"page_id": "root"},
            "properties": {"Name": {"title": {}}, "Status": {"select": {}}},
            "title": [{"type": "text", "text": {"content": "Tasks DB"}}],
        })
        ds = json.loads(create_result)
        assert ds["object"] == "data_source"
        ds_id = ds["id"]

        # Retrieve data source
        get_result = await server._tool_manager.call_tool("API-retrieve-a-data-source", {
            "data_source_id": ds_id,
        })
        retrieved = json.loads(get_result)
        assert retrieved["id"] == ds_id

        # Update data source
        update_result = await server._tool_manager.call_tool("API-update-a-data-source", {
            "data_source_id": ds_id,
            "title": [{"type": "text", "text": {"content": "Updated DB"}}],
        })
        updated = json.loads(update_result)
        assert updated["title"][0]["text"]["content"] == "Updated DB"

        # Query data source
        query_result = await server._tool_manager.call_tool("API-query-data-source", {
            "data_source_id": ds_id,
        })
        queried = json.loads(query_result)
        assert queried["object"] == "list"

        # List templates
        templates_result = await server._tool_manager.call_tool("API-list-data-source-templates", {
            "data_source_id": ds_id,
        })
        templates = json.loads(templates_result)
        assert templates["object"] == "list"

    @pytest.mark.asyncio
    async def test_database_retrieve(self, server, store):
        ds = store.create_data_source(
            parent={"page_id": "root"},
            properties={"Name": {"title": {}}},
        )
        # Find the database ID created alongside the data source
        db_id = list(store._databases.keys())[0]
        result = await server._tool_manager.call_tool("API-retrieve-a-database", {
            "database_id": db_id,
        })
        data = json.loads(result)
        assert data["object"] == "database"

    @pytest.mark.asyncio
    async def test_comment_operations(self, server, store):
        page = store.create_page(
            parent={"page_id": "root"},
            properties={"title": {"title": [{"type": "text", "text": {"content": "Commented"}}]}},
        )
        # Create comment
        create_result = await server._tool_manager.call_tool("API-create-a-comment", {
            "parent": {"page_id": page["id"]},
            "rich_text": [{"type": "text", "text": {"content": "Great page!"}}],
        })
        comment = json.loads(create_result)
        assert comment["object"] == "comment"

        # Retrieve comments
        get_result = await server._tool_manager.call_tool("API-retrieve-a-comment", {
            "block_id": page["id"],
        })
        comments = json.loads(get_result)
        assert len(comments["results"]) == 1

    @pytest.mark.asyncio
    async def test_error_handling_returns_error_json(self, server, store):
        result = await server._tool_manager.call_tool("API-retrieve-a-page", {
            "page_id": "nonexistent-id",
        })
        data = json.loads(result)
        assert data["object"] == "error"
        assert data["status"] == 404
        assert "message" in data
