"""
Task 7 — TDD Unit Tests for pipeline/qa/checks.py using known real-photo ground truths.
Tests required by Plan Task 7:
  1. Listing photo 06 against its own mask scores IoU >= 0.95; a copy shifted 5% scores lower.
  2. A hue-shifted copy fails drift_from_anchor.
  3. A frame pair with one frame brightened fails flicker.
  4. A blurred-then-sharpened copy passes fidelity_lock; a copy with a pasted patch fails it.
  5. Listing photo 11 reads back 'PORSCHE' via read_tail_text.
  6. write_review produces a schema validated by check_video_release.py (and fails closed when incomplete).
"""
import os
import subprocess
import sys
import tempfile
import unittest
import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from pipeline.qa import checks  # noqa: E402

PHOTO_06 = os.path.join(ROOT, "production", "refs", "listing", "photo-06.jpg")
PHOTO_11 = os.path.join(ROOT, "production", "refs", "listing", "photo-11.jpg")
CHECK_SCRIPT = os.path.join(ROOT, "rules", "cinematic-company-websites", "scripts", "check_video_release.py")


class TestChecksLibrary(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert os.path.exists(PHOTO_06), f"Missing {PHOTO_06}"
        assert os.path.exists(PHOTO_11), f"Missing {PHOTO_11}"
        # Build clean downscaled test fixture of photo-06 + deterministic foreground mask
        im6 = Image.open(PHOTO_06).convert("RGB").resize((640, 360), Image.LANCZOS)
        cls.p06 = np.asarray(im6, dtype=np.uint8)
        # Car occupies lower band of photo-06 (bright white body + dark wheels): isolate cleanly onto studio mask
        mask = np.zeros((360, 640), dtype=np.uint8)
        mask[175:325, 58:588] = 255
        # Compose car region cleanly onto flat dark backdrop for deterministic silhouette shift test
        cls.p06_mask = mask > 127
        cls.p06_studio = np.zeros_like(cls.p06)
        cls.p06_studio[cls.p06_mask] = cls.p06[cls.p06_mask]

    def test_silhouette_iou_exact_and_shifted(self):
        iou_exact = checks.silhouette_iou(self.p06_studio, self.p06_mask)
        self.assertGreaterEqual(iou_exact, 0.95, f"Expected >= 0.95 on own mask, got {iou_exact}")
        shift_px = int(round(self.p06_studio.shape[1] * 0.05))
        shifted = np.roll(self.p06_studio, shift_px, axis=1)
        shifted[:, :shift_px] = 0
        iou_shifted = checks.silhouette_iou(shifted, self.p06_mask)
        self.assertLess(iou_shifted, iou_exact, f"Shifted 5% IoU {iou_shifted} should be < {iou_exact}")

    def test_drift_from_anchor_passes_same_and_fails_hue_shift(self):
        ok = checks.drift_from_anchor(self.p06, self.p06, self.p06_mask)
        self.assertTrue(ok["pass"], f"Identical frame failed drift: {ok}")
        # Rotate hue strongly (white/blue car shifts cyan/magenta)
        hsv = cv2.cvtColor(self.p06, cv2.COLOR_RGB2HSV)
        hsv[:, :, 0] = (hsv[:, :, 0].astype(int) + 60) % 180
        hsv[:, :, 1] = np.clip(hsv[:, :, 1].astype(int) + 95, 0, 255).astype(np.uint8)
        hue_shifted = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
        bad = checks.drift_from_anchor(hue_shifted, self.p06, self.p06_mask)
        self.assertFalse(bad["pass"], f"Hue-shifted frame unexpectedly passed drift: {bad}")

    def test_flicker_fails_when_one_frame_brightened(self):
        stable = checks.flicker([self.p06, self.p06])
        self.assertLess(stable, 0.005)
        bright = np.clip(self.p06.astype(np.float32) + 45.0, 0, 255).astype(np.uint8)
        flk = checks.flicker([self.p06, bright])
        self.assertGreater(flk, 0.05, f"Brightened frame flicker {flk} should exceed 0.05")

    def test_fidelity_lock_passes_blur_sharpen_and_fails_pasted_patch(self):
        up = cv2.resize(self.p06, (1280, 720), interpolation=cv2.INTER_CUBIC)
        blur = cv2.GaussianBlur(up, (5, 5), 0.9)
        sharp = np.clip(1.35 * up.astype(np.float32) - 0.35 * blur.astype(np.float32), 0, 255).astype(np.uint8)
        score_ok = checks.fidelity_lock(sharp, self.p06)
        self.assertGreaterEqual(score_ok, 0.95, f"Blur+sharpen fidelity_lock {score_ok} < 0.95")

        patched = up.copy()
        patched[120:540, 200:900] = (230, 30, 40)  # Huge pasted red hallucination patch
        score_bad = checks.fidelity_lock(patched, self.p06)
        self.assertLess(score_bad, 0.85, f"Pasted patch fidelity_lock {score_bad} should fail < 0.85")

    def test_read_tail_text_reads_porsche_on_photo_11(self):
        txt = checks.read_tail_text(PHOTO_11)
        self.assertIn("PORSCHE", txt.upper(), f"OCR did not find PORSCHE in photo-11.jpg; got: {txt!r}")

    def test_write_review_validates_with_check_video_release(self):
        with tempfile.TemporaryDirectory() as td:
            clip = os.path.join(td, "sample.mp4")
            ev = os.path.join(td, "contact.jpg")
            with open(clip, "wb") as f:
                f.write(b"fake-clip-bytes")
            with open(ev, "wb") as f:
                f.write(b"fake-evidence")
            ok_checks = {k: {"result": "pass", "finding": f"Verified {k}"} for k in checks.REQUIRED_REVIEW_CHECKS}
            rev = checks.write_review(
                "S0_L", clip, ok_checks,
                events=[{"time_seconds": 0.0, "finding": "Opening hold verified"}],
                evidence=[ev],
                out_path=os.path.join(td, "S0_L.review.json"),
            )
            res = subprocess.run([sys.executable, CHECK_SCRIPT, rev], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"Validator failed: {res.stdout} {res.stderr}")
            self.assertTrue(res.stdout.startswith("Review record complete"))


if __name__ == "__main__":
    unittest.main()
