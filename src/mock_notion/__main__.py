"""Entry point: python -m mock_notion"""

import argparse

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
