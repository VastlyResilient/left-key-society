#!/usr/bin/env bash
set -euo pipefail
echo "=== Left Key Society — Phase 6 (Task 13) Colab T4 Finish ==="
nvidia-smi || true
ffmpeg -version | head -n 2
python3 -c "import cv2, PIL, numpy; print('cv2/PIL/numpy OK')"

WORK="/content/lks_p6"
rm -rf "$WORK"
mkdir -p "$WORK"
cd "$WORK"

echo "[1/4] Unpacking lks_phase6_inputs.tar from Drive..."
tar -xf "/content/drive/MyDrive/lks-911/lks_phase6_inputs.tar" -C "$WORK"

echo "[2/4] Ensuring pillow-avif-plugin (best effort)..."
pip install -q pillow-avif-plugin 2>/dev/null || true

echo "[3/4] Running colab_phase6_finish.py (unified grade, 4K/1440p H.264 -g 12, AVIF/JPEG, 2-tier 120f WebP spins, 8K pano)..."
python3 "$WORK/pipeline/colab_phase6_finish.py" --work_dir "$WORK/pipeline/work" --assets_dir "$WORK/assets"

echo "[4/4] Archiving release assets -> MyDrive/lks-911/lks_phase6_assets.tar..."
tar -cf "/content/drive/MyDrive/lks-911/lks_phase6_assets.tar" -C "$WORK" assets
ls -lh "/content/drive/MyDrive/lks-911/lks_phase6_assets.tar"
echo "=== PHASE 6 COLAB JOB DONE ==="
