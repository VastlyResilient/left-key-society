"""TDD unit tests for pipeline/proxy_qa.py (Task 4)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from pipeline import proxy_qa  # noqa: E402


class TestProxyQA(unittest.TestCase):
    def setUp(self):
        self.proxy_glb = os.environ.get(
            "LKS_PROXY_GLB",
            os.path.join(ROOT, "pipeline", "work", "proxy", "car_proxy.glb"),
        )
        self.mask_06 = os.environ.get(
            "LKS_MASK_06",
            os.path.join(ROOT, "pipeline", "work", "cutouts", "photo-06-mask.png"),
        )
        self.mask_05 = os.environ.get(
            "LKS_MASK_05",
            os.path.join(ROOT, "pipeline", "work", "cutouts", "photo-05-mask.png"),
        )

    def test_ratios_match_991_cabriolet_spec(self):
        self.assertTrue(os.path.exists(self.proxy_glb), f"Missing proxy GLB: {self.proxy_glb}")
        r = proxy_qa.ratios(self.proxy_glb)
        target_wb = 2450.0 / 4491.0
        target_hl = 1299.0 / 4491.0
        self.assertAlmostEqual(r["length_mm"], 4491.0, delta=15.0)
        self.assertLessEqual(
            abs(r["wheelbase_over_length"] - target_wb) / target_wb,
            0.02,
            f"wheelbase_over_length={r['wheelbase_over_length']:.4f} vs target {target_wb:.4f}",
        )
        self.assertLessEqual(
            abs(r["height_over_length"] - target_hl) / target_hl,
            0.04,
            f"height_over_length={r['height_over_length']:.4f} vs target {target_hl:.4f}",
        )

    def test_silhouette_iou_driver_and_passenger_profiles(self):
        self.assertTrue(os.path.exists(self.proxy_glb), f"Missing proxy GLB: {self.proxy_glb}")
        self.assertTrue(os.path.exists(self.mask_06), f"Missing mask: {self.mask_06}")
        self.assertTrue(os.path.exists(self.mask_05), f"Missing mask: {self.mask_05}")
        iou_driver = proxy_qa.silhouette_iou(self.proxy_glb, self.mask_06, azimuth=90.0)
        iou_pass = proxy_qa.silhouette_iou(self.proxy_glb, self.mask_05, azimuth=270.0)
        self.assertGreaterEqual(iou_driver, 0.85, f"Driver profile IoU {iou_driver:.4f} < 0.85")
        self.assertGreaterEqual(iou_pass, 0.85, f"Passenger profile IoU {iou_pass:.4f} < 0.85")


if __name__ == "__main__":
    unittest.main()
