"""Baseline tests for PocketMark's JSON store."""

import tempfile
import unittest
from pathlib import Path

from pocketmark.store import BookmarkStore


class BookmarkStoreTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.data_file = Path(self._tmp.name) / "bookmarks.json"

    def _store(self):
        return BookmarkStore(self.data_file)

    def test_missing_data_file_starts_empty(self):
        self.assertEqual(self._store().all(), [])

    def test_add_persists_bookmark(self):
        bookmark = self._store().add("https://example.com", "Example", ["reference"])
        self.assertEqual(bookmark["id"], 1)
        self.assertEqual(bookmark["tags"], ["reference"])
        self.assertIn("created_at", bookmark)

        reloaded = self._store().all()
        self.assertEqual(len(reloaded), 1)
        self.assertEqual(reloaded[0]["title"], "Example")
        self.assertEqual(reloaded[0]["url"], "https://example.com")

    def test_add_deduplicates_tags_and_drops_blanks(self):
        bookmark = self._store().add(
            "https://example.com",
            "Example",
            ["python", " python ", "", "cli"],
        )
        self.assertEqual(bookmark["tags"], ["python", "cli"])

    def test_ids_increment_and_are_not_reused(self):
        store = self._store()
        first = store.add("https://one.example", "One")
        second = store.add("https://two.example", "Two")
        self.assertEqual([first["id"], second["id"]], [1, 2])

        store.remove(first["id"])
        third = store.add("https://three.example", "Three")
        self.assertEqual(third["id"], 3)

    def test_list_returns_all_bookmarks_in_insertion_order(self):
        store = self._store()
        store.add("https://one.example", "One")
        store.add("https://two.example", "Two")
        self.assertEqual([b["title"] for b in store.list()], ["One", "Two"])

    def test_list_filters_by_single_tag(self):
        store = self._store()
        store.add("https://one.example", "One", ["python"])
        store.add("https://two.example", "Two", ["misc"])
        self.assertEqual([b["title"] for b in store.list(tag="python")], ["One"])
        self.assertEqual(store.list(tag="missing"), [])

    def test_find_returns_matching_bookmark(self):
        bookmark = self._store().add("https://example.com", "Example")
        self.assertIsNotNone(self._store().find(bookmark["id"]))
        self.assertIsNone(self._store().find(999))

    def test_search_matches_title_url_and_tag(self):
        store = self._store()
        store.add("https://docs.python.org", "Python Docs", ["reference"])
        self.assertEqual([b["title"] for b in store.search("Python")], ["Python Docs"])
        self.assertEqual(
            [b["title"] for b in store.search("docs.python.org")],
            ["Python Docs"],
        )
        self.assertEqual([b["title"] for b in store.search("reference")], ["Python Docs"])

    def test_search_is_case_insensitive_for_title_url_and_tag(self):
        store = self._store()
        store.add(
            "https://Example.com/Actions",
            "GitHub Actions Guide",
            ["CI"],
        )
        self.assertEqual(
            [b["title"] for b in store.search("github")],
            ["GitHub Actions Guide"],
        )
        self.assertEqual(
            [b["title"] for b in store.search("example.com/actions")],
            ["GitHub Actions Guide"],
        )
        self.assertEqual(
            [b["title"] for b in store.search("ci")],
            ["GitHub Actions Guide"],
        )
        self.assertEqual(
            [b["title"] for b in store.search("GITHUB ACTIONS")],
            ["GitHub Actions Guide"],
        )
        self.assertEqual(store.search("gitlab"), [])

    def test_search_returns_empty_list_when_nothing_matches(self):
        store = self._store()
        store.add("https://example.com", "Example")
        self.assertEqual(store.search("Ruby"), [])

    def test_remove_existing_bookmark(self):
        store = self._store()
        bookmark = store.add("https://example.com", "Example")
        store.remove(bookmark["id"])
        self.assertIsNone(store.find(bookmark["id"]))
        self.assertEqual(self._store().all(), [])


if __name__ == "__main__":
    unittest.main()
