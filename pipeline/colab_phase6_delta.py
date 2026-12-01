"""
Colab T4 Phase 6 Delta Finish (`pipeline/colab_phase6_delta.py`).
Re-encodes ONLY the three assets upgraded in Phase 5 after Run 1, using the exact same
`colab_phase6_finish.py` unified grade, grain seeds, anchor locks, and fidelity_lock:
  1. Film A_P (`a-p-1080.mp4`, `a-p-1440.mp4`) with upgraded Veo 3.1 Quality `S2_P.mp4`
  2. SPIN_L (`assets/spin/l/`, `assets/spin/l-hi/`) with upgraded Veo 3.1 Quality `seg_0, seg_1, seg_4`
  3. SPIN_P (`assets/spin/p/`, `assets/spin/p-hi/`) with upgraded Veo 3.1 Quality `seg_0, seg_1, seg_2, seg_5, seg_7`
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pipeline import colab_phase6_finish as P6


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work_dir", required=True)
    ap.add_argument("--assets_dir", required=True)
    args = ap.parse_args()

    os.makedirs(args.assets_dir, exist_ok=True)
    report = {"files_mb": {}, "spin": {}}

    print("=== PHASE 6 DELTA [1/3]: Film A_P (upgraded S2_P) ===", flush=True)
    p_renditions = [("1080", 1080, 1920, 20), ("1440", 1440, 2560, 22)]
    pa_map, pa_sz = P6.encode_film_dual_res(args.work_dir, args.assets_dir, "P", "A", P6.CLIP_SPECS, p_renditions)
    report["P_A"] = pa_map
    report["files_mb"].update(pa_sz)

    print("=== PHASE 6 DELTA [2/3]: SPIN_L (upgraded seg 0/1/4) ===", flush=True)
    report["spin"]["L"] = P6.export_spin_120(args.work_dir, args.assets_dir, "L")

    print("=== PHASE 6 DELTA [3/3]: SPIN_P (upgraded seg 0/1/2/5/7) ===", flush=True)
    report["spin"]["P"] = P6.export_spin_120(args.work_dir, args.assets_dir, "P")

    rep_path = os.path.join(args.assets_dir, "phase6_delta_report.json")
    with open(rep_path, "w") as fh:
        json.dump(report, fh, indent=2)
    print("=== PHASE 6 DELTA COMPLETE ===", json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
