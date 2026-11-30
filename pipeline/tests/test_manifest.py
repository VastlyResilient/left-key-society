"""TDD unit tests for pipeline/manifest.py (Task 5)."""
import hashlib
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from pipeline.manifest import Manifest  # noqa: E402


class TestManifest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mpath = os.path.join(self.tmp.name, "manifest.json")
        self.m = Manifest(self.mpath, stale_seconds=0.05)

    def tearDown(self):
        self.tmp.cleanup()

    def test_stale_running_job_is_reclaimed_by_next_pending(self):
        self.m.add("K0_L", "still", "L", {"seed": 7})
        job = self.m.next_pending("still")
        self.assertEqual(job["job_id"], "K0_L")
        self.m.claim("K0_L", worker_pid=999999)
        # Simulate killed process by forcing an expired heartbeat timestamp
        data = self.m._load()
        data["jobs"]["K0_L"]["claimed_at"] = 1.0
        self.m._save(data)
        reclaimed = self.m.next_pending("still")
        self.assertIsNotNone(reclaimed)
        self.assertEqual(reclaimed["job_id"], "K0_L")

    def test_accepted_job_is_never_returned(self):
        self.m.add("K1_L", "still", "L", {"seed": 11})
        out_file = os.path.join(self.tmp.name, "K1_L.png")
        with open(out_file, "wb") as f:
            f.write(b"fake-png-bytes-123")
        digest = hashlib.sha256(b"fake-png-bytes-123").hexdigest()
        self.m.claim("K1_L")
        self.m.complete("K1_L", out_file, digest, accepted=True)
        self.assertIsNone(self.m.next_pending("still"))

    def test_complete_refuses_mismatched_sha256(self):
        self.m.add("S2_L", "clip", "L", {"seed": 3})
        out_file = os.path.join(self.tmp.name, "S2_L.mp4")
        with open(out_file, "wb") as f:
            f.write(b"actual-video-payload")
        self.m.claim("S2_L")
        with self.assertRaises(ValueError):
            self.m.complete("S2_L", out_file, "0" * 64)

    def test_fail_marks_qa_fail_and_records_reason(self):
        self.m.add("S0_L", "clip", "L", {"seed": 1})
        self.m.claim("S0_L")
        self.m.fail("S0_L", "wheel spoke drift")
        rec = self.m.get("S0_L")
        self.assertEqual(rec["status"], "qa_fail")
        self.assertIn("wheel spoke drift", rec["reason"])


if __name__ == "__main__":
    unittest.main()
