import unittest
from datetime import datetime,timezone
from src.daily_verse_worker import select,slot,generate
from pathlib import Path
import tempfile
from unittest.mock import patch


class WorkerTests(unittest.TestCase):
    def test_selection(self):
        entries=[{"id":i,"verification_status":"verified","doctrinal_review":d} for i,d in (("a","not_required"),("b","pending"),("c","not_required"))]
        self.assertEqual(select({"a"},entries),"c")
        self.assertIsNone(select({"a","c"},entries))
    def test_eastern_dst(self):
        for month,hour in ((1,12),(7,11)):
            now=datetime(2026,month,3,9,tzinfo=timezone.utc)
            due=slot(now,set())
            self.assertEqual(due.hour,7)
            self.assertEqual(due.astimezone(timezone.utc).hour,hour)
            self.assertEqual(slot(now,{due.astimezone(timezone.utc).isoformat()}).hour,20)
    def test_retry_only_recoverable(self):
        with tempfile.TemporaryDirectory() as tmp,patch("src.daily_verse_worker.time.sleep"):
            calls=[]
            def transient(path,ident):
                calls.append(path)
                if len(calls)<3:
                    raise OSError("temporary")
            self.assertEqual(generate(Path(tmp),"v",transient).name,"attempt-3")
            self.assertEqual(len(calls),3)
            def invalid(*a):
                raise ValueError("bad scripture")
            with self.assertRaises(ValueError):
                generate(Path(tmp),"v",invalid)
