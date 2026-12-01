#!/usr/bin/env bash
set -euo pipefail
echo "=== Left Key Society — Phase 6 Delta Final Finish ==="
nvidia-smi || true
ffmpeg -version | head -n 2
python3 -c "import cv2, PIL, numpy; print('cv2/PIL/numpy OK')"

WORK="/content/lks_p6_delta"
rm -rf "$WORK"
mkdir -p "$WORK"
cd "$WORK"

echo "[1/3] Unpacking lks_phase6_delta_inputs.tar from Drive..."
tar -xf "/content/drive/MyDrive/lks-911/lks_phase6_delta_inputs.tar" -C "$WORK"

echo "[2/3] Running colab_phase6_delta.py (Film A_P + SPIN_L + SPIN_P)..."
python3 "$WORK/pipeline/colab_phase6_delta.py" --work_dir "$WORK/pipeline/work" --assets_dir "$WORK/assets"

echo "[3/3] Archiving delta assets -> MyDrive/lks-911/lks_phase6_delta_assets.tar..."
tar -cf "/content/drive/MyDrive/lks-911/lks_phase6_delta_assets.tar" -C "$WORK" assets
ls -lh "/content/drive/MyDrive/lks-911/lks_phase6_delta_assets.tar"
echo "=== PHASE 6 DELTA COLAB JOB DONE ==="
