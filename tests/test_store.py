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
