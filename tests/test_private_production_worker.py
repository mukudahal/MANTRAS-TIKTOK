import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.private_production_worker import tick


class PrivateWorkerTests(unittest.TestCase):
    def test_held_empty_inbox_never_touches_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            def forbidden(*args):
                self.fail("Held worker must not call delivery")
            result = tick(Path(tmp), delivery=forbidden,
                          policy={"release": {"enabled": False}})
            self.assertEqual(result["ready_unqueued"], {"morning": 0, "evening": 0})
            self.assertEqual(result["replenish_unqueued"], {"morning": 2, "evening": 2})
            self.assertFalse(result["generation_connected"])

    def test_missing_live_ledger_never_bootstraps(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "existing durable ledger"):
                tick(Path(tmp), policy={"release": {"enabled": True}})
            self.assertFalse((Path(tmp) / "reserve" / ".buffer-delivery.sqlite3").exists())
