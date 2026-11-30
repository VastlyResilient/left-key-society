"""Task 8 — TDD Unit Tests for pipeline/prompts.py."""
import os
import sys
import unittest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from pipeline.prompts import build_prompt, ROOF_UP_PHOTOS, SHOT_TO_ANCHOR_MAP  # noqa: E402


class TestPrompts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "production", "car-bible.yaml"), "r", encoding="utf-8") as fh:
            cls.bible = yaml.safe_load(fh)

    def test_all_shots_and_anchors_meet_invariants(self):
        targets = list(SHOT_TO_ANCHOR_MAP.keys()) + list(self.bible["view_map"].keys())
        id_lines = self.bible["identity"]["summary_lines"]
        forbidden = self.bible["forbidden"]

        for tid in targets:
            for orient in ("L", "P"):
                out = build_prompt(tid, orient)
                prompt = out["prompt"]
                # 1. Every identity line from car-bible.yaml appears
                for line in id_lines:
                    self.assertIn(line, prompt, f"Missing identity line {line!r} in {tid}_{orient}")
                # 2. Zero forbidden terms stated anywhere in prompt
                pl = prompt.lower()
                for bad in forbidden:
                    self.assertNotIn(bad.lower(), pl, f"Forbidden term {bad!r} leaked into {tid}_{orient}")
                # 3. Reference photos come strictly from view_map and NEVER start with a roof-up photo
                self.assertTrue(len(out["refs"]) >= 1)
                first_name = os.path.basename(out["refs"][0])
                self.assertNotIn(first_name, ROOF_UP_PHOTOS, f"Roof-up photo {first_name} came first for {tid}_{orient}")
                if tid in self.bible["view_map"]:
                    allowed = set(self.bible["view_map"][tid])
                    for rp in out["refs"]:
                        self.assertIn(os.path.basename(rp), allowed)
                # 4. Mandated 5-block prompt order
                pos_ref = prompt.index("REFERENCE ANCHOR:")
                pos_cam = prompt.index("CAMERA (")
                pos_act = prompt.index("CHRONOLOGICAL ACTION:")
                pos_fix = prompt.index("WHAT STAYS FIXED:")
                pos_end = prompt.index("END STATE:")
                self.assertTrue(pos_ref < pos_cam < pos_act < pos_fix < pos_end)


if __name__ == "__main__":
    unittest.main()
