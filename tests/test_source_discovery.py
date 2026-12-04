import json
import tempfile
import unittest
from src.source_discovery import inventory, acquire_reference

class SourceDiscoveryTests(unittest.TestCase):
    def test_dynamic_tree_keeps_new_files_held(self):
        source = {"kind": "github", "location": "owner/repo", "branch": "main"}
        obj = {"truncated": False, "tree": [{"type": "blob", "path": "new/chapter.json", "sha": "abc"}]}
        self.assertEqual(inventory(source, lambda _: json.dumps(obj).encode())[0]["status"], "held")
        obj["truncated"] = True
        with self.assertRaises(ValueError):
            inventory(source, lambda _: json.dumps(obj).encode())

    def test_unknown_rights_cannot_download(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                acquire_reference({"policy": "discovery_only"}, d, lambda _: b"")

    def test_reference_hash_and_hold(self):
        source = {"id": "test", "kind": "gutenberg", "policy": "held_reference_download",
                  "license": "public domain in USA", "edition": "test",
                  "location": "https://www.gutenberg.org/ebooks/24869",
                  "download": "https://www.gutenberg.org/cache/epub/24869/pg24869.txt"}
        with tempfile.TemporaryDirectory() as d:
            r = acquire_reference(source, d, lambda _: b"PROJECT GUTENBERG " * 100)
            self.assertEqual(len(r["sha256"]), 64)
            self.assertFalse(r["publication_ready"])
