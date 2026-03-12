#!/usr/bin/env bash
set -euo pipefail

# Wrapper around upstream Depth-Anything-V2 inference
# Usage: scripts/run_depth_anything.sh <img-path> <out-dir> [encoder] [input-size]

IMG_PATH="${1:-}"
OUT_DIR="${2:-outputs/depth}"
ENCODER="${3:-vitl}"
INPUT_SIZE="${4:-518}"

if [[ -z "$IMG_PATH" ]]; then
  echo "Usage: $0 <img-path> <out-dir> [encoder:vits|vitb|vitl|vitg] [input-size]"
  exit 1
fi

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
UPSTREAM="$ROOT_DIR/third_party/depth-anything-v2"

if [[ ! -d "$UPSTREAM" ]]; then
  echo "Missing submodule: $UPSTREAM"
  echo "Run: git submodule update --init --recursive"
  exit 1
fi

mkdir -p "$OUT_DIR"
cd "$UPSTREAM"

if [[ ! -d ".venv" ]]; then
  python3 -m venv .venv
  source .venv/bin/activate
  python -m pip install -U pip setuptools wheel
  pip install -r requirements.txt
else
  source .venv/bin/activate
fi

if [[ ! -f "checkpoints/depth_anything_v2_${ENCODER}.pth" ]]; then
  echo "[p2w] Missing checkpoint: checkpoints/depth_anything_v2_${ENCODER}.pth"
  echo "Download V2 checkpoint from upstream README and place it under: $UPSTREAM/checkpoints"
  echo "Note: licensing differs by model size (Small vs Base/Large/Giant)."
fi

python run.py --encoder "$ENCODER" --img-path "$IMG_PATH" --outdir "$OUT_DIR" --input-size "$INPUT_SIZE"
echo "Depth output generated in: $OUT_DIR"
