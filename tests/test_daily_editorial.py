import unittest
from hashlib import sha256
from src.daily_editorial import choose, editorial_catalog, load_editorial_policy, next_evening, scene_hashes

def asset(name):
    return sha256(name.encode()).hexdigest()

def candidate(material):
    return {"slot": material["slot"], "editorial_key": material["key"]}

def reviewed(material):
    return {**candidate(material), "canonical_text": material["canonical_text"],
            "daily_scene_review": {"reviewer": "review fixture", "script_sha256": material["script_sha256"],
               "scenes": [dict(beat=b["id"], sha256=asset(material["key"]+b["id"]),
                               source_kind="generated_motion", matches_beat=True,
                               style_continuity=True, usage_rights=True)
                          for b in material["beats"]]}}

class DailyEditorialTests(unittest.TestCase):
    def setUp(self):
        self.verses, self.serial = editorial_catalog(load_editorial_policy())
        self.a, self.b = self.serial

    def test_actual_catalog_and_scene_plan(self):
        self.assertEqual([m["key"] for m in self.serial],
                         ["story_nachiketa_ep01", "story_nachiketa_ep02"])
        self.assertEqual([b["id"] for b in self.verses[0]["beats"]], ["recitation", "meaning"])
        self.assertEqual(self.b["beats"][0]["id"], "recap")

    def test_verified_scripture_inventory_is_available_without_held_doctrine(self):
        keys = [v["key"] for v in self.verses]
        self.assertEqual(keys[0], "verse_rigveda_3_62_10")
        self.assertGreaterEqual(len(keys), 61)
        self.assertEqual(len(keys), len(set(keys)))
        self.assertIn("verse_bhagavad_gita_2_47", keys)
        self.assertNotIn("verse_bhagavad_gita_3_35", keys)
        self.assertNotIn("verse_bhagavad_gita_2_16", keys)

    def test_new_morning_cannot_repeat(self):
        v = candidate(self.verses[0])
        self.assertEqual(choose("morning", [v], self.verses, self.serial, []), v)
        self.assertIsNone(choose("morning", [v], self.verses, self.serial, [v]))
        self.assertIsNone(choose("morning", [v], self.verses, self.serial, [],
                                 used_verse_keys={v["editorial_key"]}))

    def test_story_waits_for_sent_no_skip(self):
        a,b = map(candidate,self.serial)
        self.assertEqual(choose("evening",[b,a],self.verses,self.serial,[]),a)
        self.assertIsNone(choose("evening",[b],self.verses,self.serial,[]))
        self.assertIsNone(next_evening(self.serial,[{**a,"state":"scheduled"}]))
        self.assertEqual(next_evening(self.serial,[{**a,"state":"sent"}]),self.b)
        with self.assertRaisesRegex(ValueError,"skips"):
            next_evening(self.serial,[{**b,"state":"sent"}])

    def test_reserve_can_plan_consecutive_confirmed_queued_episodes(self):
        a, b = map(candidate, self.serial)
        self.assertEqual(choose("evening", [b], self.verses, self.serial,
                                [{**a, "state": "scheduled"}],
                                allow_scheduled=True), b)
        self.assertIsNone(next_evening(self.serial, [{**a, "state": "failed"}],
                                       allow_scheduled=True))
        with self.assertRaisesRegex(ValueError, "skips"):
            next_evening(self.serial, [{**b, "state": "scheduled"}],
                         allow_scheduled=True)

    def test_moves_to_next_story_only_after_finale(self):
        seq = [self.a,self.b,{**self.a,"key":"story_next_ep01","story_id":"next"}]
        rows = [{**candidate(x),"state":"sent"} for x in self.serial]
        self.assertEqual(next_evening(seq,rows)["story_id"],"next")
        self.assertIsNone(next_evening(self.serial,rows))

    def test_rejects_wrong_script_or_wrong_scene(self):
        for fault in ("hash", "omit", "order", "still", "unrelated"):
            r=reviewed(self.b); ev=r["daily_scene_review"]
            if fault=="hash": ev["script_sha256"]=self.a["script_sha256"]
            elif fault=="omit": ev["scenes"].pop()
            elif fault=="order": ev["scenes"].reverse()
            elif fault=="still": ev["scenes"][0]["source_kind"]="still"
            else: ev["scenes"][0]["matches_beat"]=False
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                scene_hashes(r,self.b)

    def test_rejects_reused_scene_even_with_another_script(self):
        used=scene_hashes(reviewed(self.a),self.a)
        r=reviewed(self.b)
        self.assertTrue(scene_hashes(r,self.b,used))
        r["daily_scene_review"]["scenes"][0]["sha256"]=used[0]
        with self.assertRaisesRegex(ValueError,"reused"):
            scene_hashes(r,self.b,used)

if __name__=="__main__":
    unittest.main()
