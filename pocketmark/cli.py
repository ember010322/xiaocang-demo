"""Command-line interface for PocketMark."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, Optional, Sequence

from .store import BookmarkStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pocketmark",
        description="A tiny command-line bookmark manager backed by a JSON file.",
    )
    parser.add_argument(
        "--data",
        metavar="FILE",
        help="Path to the JSON data file (default: $POCKETMARK_DATA or ~/.pocketmark/bookmarks.json).",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    add_parser = subparsers.add_parser("add", help="Add a bookmark.")
    add_parser.add_argument("url", help="Bookmark URL.")
    add_parser.add_argument("--title", required=True, help="Bookmark title.")
    add_parser.add_argument(
        "--tag",
        action="append",
        default=[],
        dest="tags",
        help="Tag to attach; may be repeated.",
    )

    list_parser = subparsers.add_parser("list", help="List bookmarks.")
    list_parser.add_argument("--tag", help="Only list bookmarks with this tag.")
    list_parser.add_argument(
        "--json", action="store_true", dest="json_output", help="Output as JSON."
    )

    search_parser = subparsers.add_parser("search", help="Search bookmarks.")
    search_parser.add_argument("query", help="Search query.")
    search_parser.add_argument(
        "--json", action="store_true", dest="json_output", help="Output as JSON."
    )

    remove_parser = subparsers.add_parser("remove", help="Remove a bookmark by id.")
    remove_parser.add_argument("id", type=int, help="Bookmark id.")

    return parser


def _print_bookmarks(bookmarks: Sequence[Dict[str, Any]]) -> None:
    if not bookmarks:
        print("No bookmarks found.")
        return
    for bookmark in bookmarks:
        tags = ", ".join(bookmark.get("tags", [])) or "(none)"
        print("#{} {}".format(bookmark["id"], bookmark["title"]))
        print("   url: {}".format(bookmark["url"]))
        print("   tags: {}".format(tags))


def _print_bookmarks_json(bookmarks: Sequence[Dict[str, Any]]) -> None:
    payload = [
        {
            "id": bookmark.get("id"),
            "title": bookmark.get("title", ""),
            "url": bookmark.get("url", ""),
            "tags": list(bookmark.get("tags", [])),
        }
        for bookmark in bookmarks
    ]
    print(json.dumps(payload, ensure_ascii=False))


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    store = BookmarkStore(args.data)

    if args.command == "add":
        bookmark = store.add(args.url, args.title, args.tags)
        print("Added bookmark #{}: {}".format(bookmark["id"], bookmark["title"]))
    elif args.command == "list":
        bookmarks = store.list(tag=args.tag)
        if args.json_output:
            _print_bookmarks_json(bookmarks)
        else:
            _print_bookmarks(bookmarks)
    elif args.command == "search":
        bookmarks = store.search(args.query)
        if args.json_output:
            _print_bookmarks_json(bookmarks)
        else:
            _print_bookmarks(bookmarks)
    elif args.command == "remove":
        store.remove(args.id)
        print("Removed bookmark #{}".format(args.id))
    else:  # pragma: no cover - argparse enforces a valid command
        parser.error("Unknown command: {}".format(args.command))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
