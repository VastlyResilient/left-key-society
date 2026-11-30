#!/usr/bin/env bash
# Task 13 — Delivery H.264 Scrub Encoder (`-g 12`, yuv420p, +faststart, no audio)
# Usage: bash pipeline/encode.sh <frames_dir> <out_mp4> <width> <height> [fps=24] [crf=18]
set -euo pipefail
FRAMES_DIR="$1"
OUT_MP4="$2"
W="$3"
H="$4"
FPS="${5:-24}"
CRF="${6:-18}"

mkdir -p "$(dirname "$OUT_MP4")"
ffmpeg -v error -y \
  -framerate "$FPS" \
  -i "${FRAMES_DIR}/%04d.png" \
  -vf "scale=${W}:${H}:flags=lanczos" \
  -c:v libx264 -preset medium -crf "$CRF" \
  -g 12 -keyint_min 12 -sc_threshold 0 \
  -pix_fmt yuv420p -an -movflags +faststart \
  "$OUT_MP4"
ls -lh "$OUT_MP4"
