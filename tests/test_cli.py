"""Baseline end-to-end tests for the PocketMark command line interface."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class PocketMarkCliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.data_file = Path(self._tmp.name) / "bookmarks.json"
        self.env = os.environ.copy()
        self.env["POCKETMARK_DATA"] = str(self.data_file)

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "pocketmark", *args],
            cwd=str(ROOT),
            env=self.env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

    def test_add_then_list(self):
        added = self.run_cli(
            "add",
            "https://example.com",
            "--title",
            "Example",
            "--tag",
            "reference",
        )
        self.assertEqual(added.returncode, 0, added.stderr)
        self.assertIn("Added bookmark #1", added.stdout)

        listed = self.run_cli("list")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertIn("Example", listed.stdout)
        self.assertIn("https://example.com", listed.stdout)
        self.assertIn("reference", listed.stdout)

    def test_add_writes_json_data_file(self):
        result = self.run_cli("add", "https://example.com", "--title", "Example")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(self.data_file.read_text(encoding="utf-8"))
        self.assertEqual(data["bookmarks"][0]["url"], "https://example.com")
        self.assertEqual(data["bookmarks"][0]["tags"], [])

    def test_list_with_single_tag(self):
        self.run_cli(
            "add", "https://python.example", "--title", "Python", "--tag", "python"
        )
        self.run_cli("add", "https://misc.example", "--title", "Misc", "--tag", "misc")

        result = self.run_cli("list", "--tag", "python")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Python", result.stdout)
        self.assertNotIn("Misc", result.stdout)

    def test_search_exact_case(self):
        self.run_cli("add", "https://docs.python.org", "--title", "Python Docs")

        found = self.run_cli("search", "Python")
        self.assertEqual(found.returncode, 0, found.stderr)
        self.assertIn("Python Docs", found.stdout)

        missing = self.run_cli("search", "Ruby")
        self.assertEqual(missing.returncode, 0, missing.stderr)
        self.assertIn("No bookmarks found.", missing.stdout)

    def test_remove_existing_bookmark(self):
        self.run_cli("add", "https://example.com", "--title", "Example")

        removed = self.run_cli("remove", "1")
        self.assertEqual(removed.returncode, 0, removed.stderr)
        self.assertIn("Removed bookmark #1", removed.stdout)

        listed = self.run_cli("list")
        self.assertIn("No bookmarks found.", listed.stdout)

    def test_data_option_overrides_environment(self):
        other_file = Path(self._tmp.name) / "other.json"
        result = self.run_cli(
            "--data", str(other_file), "add", "https://example.com", "--title", "Other"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(other_file.exists())
        self.assertFalse(self.data_file.exists())

    def test_list_json_output(self):
        self.run_cli(
            "add", "https://example.com", "--title", "Example", "--tag", "reference"
        )

        result = self.run_cli("list", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["id"], 1)
        self.assertEqual(data[0]["title"], "Example")
        self.assertEqual(data[0]["url"], "https://example.com")
        self.assertEqual(data[0]["tags"], ["reference"])

    def test_list_json_with_tag_filter(self):
        self.run_cli(
            "add", "https://python.example", "--title", "Python", "--tag", "python"
        )
        self.run_cli("add", "https://misc.example", "--title", "Misc", "--tag", "misc")

        text_result = self.run_cli("list", "--tag", "python")
        json_result = self.run_cli("list", "--json", "--tag", "python")
        self.assertEqual(json_result.returncode, 0, json_result.stderr)

        data = json.loads(json_result.stdout)
        self.assertEqual([item["title"] for item in data], ["Python"])
        self.assertEqual(data[0]["tags"], ["python"])
        self.assertIn("Python", text_result.stdout)
        self.assertNotIn("Misc", text_result.stdout)

    def test_search_json_output(self):
        self.run_cli(
            "add", "https://docs.python.org", "--title", "Python Docs", "--tag", "reference"
        )
        self.run_cli("add", "https://ruby-lang.org", "--title", "Ruby", "--tag", "misc")

        result = self.run_cli("search", "Python", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["id"], 1)
        self.assertEqual(data[0]["title"], "Python Docs")
        self.assertEqual(data[0]["url"], "https://docs.python.org")
        self.assertEqual(data[0]["tags"], ["reference"])

    def test_json_empty_results_are_empty_arrays(self):
        listed = self.run_cli("list", "--json")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertEqual(json.loads(listed.stdout), [])

        self.run_cli("add", "https://example.com", "--title", "Example")

        missing = self.run_cli("search", "Ruby", "--json")
        self.assertEqual(missing.returncode, 0, missing.stderr)
        self.assertEqual(json.loads(missing.stdout), [])

        unmatched_tag = self.run_cli("list", "--tag", "missing", "--json")
        self.assertEqual(unmatched_tag.returncode, 0, unmatched_tag.stderr)
        self.assertEqual(json.loads(unmatched_tag.stdout), [])

    def test_missing_command_exits_non_zero(self):
        result = self.run_cli()
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
