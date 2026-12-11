import hashlib
from pathlib import Path
import tempfile
import unittest
from src.buffer_draft_batch import deliver,draft_input,DeliveryUncertain


class Ledger:
    def __init__(self):
        self.rows={}
        self.states=[]
    def save(self,ident,row):
        self.rows[ident]=row
        self.states.append(row["state"])


class DraftBatchTests(unittest.TestCase):
    def test_draft_only(self):
        d=draft_input("a"*24,"भगवद्गीता 2.14 जीवनको सत्य र धैर्यको सन्देश\n#Gita #Mantra #NepaliBhakti")
        self.assertIs(d["saveToDraft"],True)
        self.assertNotIn("dueAt",d)
    def test_no_repeat_after_uncertain_upload(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"a.mp4";p.write_bytes(b"data")
            ledger=Ledger();digest=hashlib.sha256(b"data").hexdigest()
            def fail(*a):
                raise DeliveryUncertain("uncertain")
            with self.assertRaises(DeliveryUncertain):
                deliver(ledger,"fake","v",digest,p,"caption",uploader=fail)
            with self.assertRaisesRegex(DeliveryUncertain,"unresolved"):
                deliver(ledger,"fake","v",digest,p,"caption",uploader=lambda *a:self.fail("retry"))
            self.assertEqual(ledger.states,["upload_intent"])
    def test_verified_draft_is_not_recreated(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/"a.mp4";p.write_bytes(b"data")
            ledger=Ledger();digest=hashlib.sha256(b"data").hexdigest()
            opts=dict(uploader=lambda *a:"a"*24,creator=lambda *a:"b"*24,reader=lambda *a:True)
            deliver(ledger,"fake","v",digest,p,"caption",**opts)
            self.assertEqual(ledger.states,["upload_intent","create_intent","verify_intent","draft"])
            deliver(ledger,"fake","v",digest,p,"caption",uploader=lambda *a:self.fail("duplicate"),reader=lambda *a:True)
