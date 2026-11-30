"""Task 10 — TDD Unit Tests for pipeline/pano_build.py spherical projection math."""
import os
import sys
import unittest
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from pipeline import pano_build  # noqa: E402


class TestPanoMath(unittest.TestCase):
    def test_round_trip_under_1px_across_five_yaw_pitch_settings(self):
        settings = [
            (0.0, 0.0),
            (-58.0, -10.0),
            (54.0, -12.0),
            (176.0, -16.0),
            (4.0, -36.0),
        ]
        for yaw, pitch in settings:
            err = pano_build.round_trip_pixel_error(
                tile_w=256, tile_h=256, eq_w=2048, eq_h=1024,
                fov_h_deg=100.0, yaw_deg=yaw, pitch_deg=pitch,
            )
            self.assertLessEqual(err, 1.0, f"Round-trip error {err:.4f} px > 1.0 px at yaw={yaw}, pitch={pitch}")

    def test_image_round_trip_preserves_dot_centroid_within_1px(self):
        # Render synthetic bright crosshair dot in a 100-deg perspective tile, project -> equirect -> back
        tile = np.zeros((256, 256, 3), dtype=np.uint8)
        cx, cy = 148, 112
        cv2.circle(tile, (cx, cy), 4, (255, 255, 255), -1)
        for yaw, pitch in [(0.0, -7.0), (-60.0, -10.0), (175.0, -15.0)]:
            eq, _ = pano_build.perspective_to_equirect(tile, 2048, 1024, 100.0, yaw, pitch)
            rt = pano_build.equirect_to_perspective(eq, 256, 256, 100.0, yaw, pitch)
            ys, xs = np.where(rt[:, :, 0] > 100)
            self.assertGreater(len(xs), 0, f"Lost dot at yaw={yaw}, pitch={pitch}")
            dist = float(np.hypot(xs.mean() - cx, ys.mean() - cy))
            self.assertLessEqual(dist, 1.0, f"Image round-trip shift {dist:.3f} px > 1 px at yaw={yaw}, pitch={pitch}")


if __name__ == "__main__":
    unittest.main()
