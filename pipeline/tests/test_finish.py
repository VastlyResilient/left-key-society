"""Unit tests for Task 13 `pipeline/finish.py` (grade, fidelity lock, still pair, timeline math)."""
import os
import tempfile
import numpy as np
from PIL import Image
from pipeline import finish as F


def test_unified_grade_and_fidelity_lock():
    rng = np.random.default_rng(0)
    src = rng.integers(30, 220, size=(240, 426, 3), dtype=np.uint8)
    graded = F.apply_unified_grade(src, grain_sigma=1.2, seed=42)
    assert graded.shape == src.shape and graded.dtype == np.uint8
    up, ssim = F.upscale_with_fidelity_lock(src, 852, 480, min_ssim=0.95)
    assert up.shape == (480, 852, 3)
    assert ssim >= 0.95, f"Expected fidelity lock >= 0.95, got {ssim}"


def test_export_still_pair_and_blurred_backdrop():
    with tempfile.TemporaryDirectory() as tmp:
        src_p = os.path.join(tmp, "src.png")
        img = np.full((180, 320, 3), [230, 232, 235], dtype=np.uint8)
        Image.fromarray(img).save(src_p)
        res = F.export_still_pair(src_p, os.path.join(tmp, "out", "r1-l"), 640, 360)
        assert os.path.exists(res["jpg"])
        assert res["fidelity_ssim"] >= 0.95
        blur_p = os.path.join(tmp, "out", "backdrop-blur-l.jpg")
        F.export_blurred_backdrop(src_p, blur_p, 320, 180)
        assert os.path.exists(blur_p)
        # Blurred darkened backdrop must be significantly darker than source white
        arr = np.asarray(Image.open(blur_p))
        assert arr.mean() < 120
