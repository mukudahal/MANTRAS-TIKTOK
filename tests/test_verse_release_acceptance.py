import unittest
from src.verse_release_acceptance import evaluate,verify_four


class AcceptanceTests(unittest.TestCase):
    def test_history_required_even_with_four_approved_drafts(self):
        four=[{"content_id":str(i)} for i in range(4)]
        result=evaluate(four,[],{})
        self.assertTrue(result["technical_video_and_draft_checks_passed"])
        self.assertFalse(result["pre_release_passed"])
        self.assertTrue(evaluate(four,[{"mantra_id":"old"}],{"history_reconciled":True})["pre_release_passed"])
    def test_duplicate_and_missing_fail_before_api(self):
        from src.buffer_draft_batch import INITIAL
        def forbidden(*a):
            self.fail("API should not be reached")
        with self.assertRaisesRegex(ValueError,"Four initial"):
            verify_four({},None,"",reader=forbidden)
        rows={i:{"sha256":"same","post_id":i,"asset_id":i} for i in INITIAL}
        with self.assertRaisesRegex(ValueError,"distinct sha256"):
            verify_four(rows,None,"",reader=forbidden)
