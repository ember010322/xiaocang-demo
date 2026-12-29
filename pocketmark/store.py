"""JSON-backed bookmark storage for PocketMark."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


DEFAULT_DATA_FILE = Path.home() / ".pocketmark" / "bookmarks.json"
DATA_ENV_VAR = "POCKETMARK_DATA"
SCHEMA_VERSION = 1


class BookmarkStore:
    """Read and write PocketMark bookmarks in a JSON file."""

    def __init__(self, path: Optional[os.PathLike] = None) -> None:
        if path is None:
            path = os.environ.get(DATA_ENV_VAR) or DEFAULT_DATA_FILE
        self.path = Path(path).expanduser()
        self._data = self._load()

    def _empty_data(self) -> Dict[str, Any]:
        return {"version": SCHEMA_VERSION, "next_id": 1, "bookmarks": []}

    def _load(self) -> Dict[str, Any]:
        if not self.path.exists():
            return self._empty_data()
        with self.path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        if not isinstance(data, dict) or not isinstance(data.get("bookmarks"), list):
            raise ValueError("Invalid PocketMark data file: {}".format(self.path))
        data.setdefault("version", SCHEMA_VERSION)
        data.setdefault("next_id", self._next_id_from(data["bookmarks"]))
        return data

    @staticmethod
    def _next_id_from(bookmarks: Iterable[Dict[str, Any]]) -> int:
        highest = 0
        for bookmark in bookmarks:
            try:
                highest = max(highest, int(bookmark.get("id", 0)))
            except (AttributeError, TypeError, ValueError):
                continue
        return highest + 1

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.path.with_name(self.path.name + ".tmp")
        with tmp_path.open("w", encoding="utf-8") as handle:
            json.dump(self._data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(tmp_path, self.path)

    def add(
        self,
        url: str,
        title: str,
        tags: Optional[Iterable[str]] = None,
    ) -> Dict[str, Any]:
        """Add a bookmark and return a copy of the stored record."""
        cleaned_tags: List[str] = []
        for tag in tags or []:
            tag = tag.strip()
            if tag and tag not in cleaned_tags:
                cleaned_tags.append(tag)
        bookmark = {
            "id": self._data["next_id"],
            "url": url,
            "title": title,
            "tags": cleaned_tags,
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        self._data["next_id"] += 1
        self._data["bookmarks"].append(bookmark)
        self._save()
        return dict(bookmark)

    def all(self) -> List[Dict[str, Any]]:
        """Return all bookmarks in insertion order."""
        return list(self._data["bookmarks"])

    def find(self, bookmark_id: int) -> Optional[Dict[str, Any]]:
        """Return the bookmark with the given id, or None."""
        for bookmark in self._data["bookmarks"]:
            if bookmark.get("id") == bookmark_id:
                return bookmark
        return None

    def list(self, tag: Optional[str] = None) -> List[Dict[str, Any]]:
        """Return bookmarks, optionally filtered by a tag."""
        bookmarks = self.all()
        if tag is None:
            return bookmarks
        return [b for b in bookmarks if b.get("tags") and b["tags"][0] == tag]

    def search(self, query: str) -> List[Dict[str, Any]]:
        """Search bookmarks by title, URL and tags (case-insensitive)."""
        needle = query.casefold()
        matches: List[Dict[str, Any]] = []
        for bookmark in self.all():
            haystacks = [bookmark.get("title", ""), bookmark.get("url", "")]
            haystacks.extend(bookmark.get("tags", []))
            if any(needle in value.casefold() for value in haystacks):
                matches.append(bookmark)
        return matches

    def remove(self, bookmark_id: int) -> None:
        """Remove the bookmark with the given id."""
        for index, bookmark in enumerate(self._data["bookmarks"]):
            if bookmark.get("id") == bookmark_id:
                del self._data["bookmarks"][index]
                self._save()
                return
        raise KeyError("No bookmark with id {}".format(bookmark_id))
