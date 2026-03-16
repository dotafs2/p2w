#!/usr/bin/env python3
"""Depth partition utility.

Given an RGB image and a depth image, produce:
- 3-way depth partition masks: far/mid/near
- 5-bin depth partition map
- overlay visualization on RGB image
- summary JSON (quantiles + area ratios)

Notes:
- If depth image dimensions do not match the RGB image, the script tries to
  auto-align by taking the right-most crop with RGB dimensions (common for
  side-by-side demo composites).
- For RGB depth visualizations, depth is derived from grayscale luminance.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def load_rgb(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)


def load_depth_aligned(depth_path: Path, target_w: int, target_h: int) -> np.ndarray:
    d = np.asarray(Image.open(depth_path).convert("RGB"), dtype=np.uint8)
    h, w, _ = d.shape

    # If exactly matching, use directly.
    if (w, h) == (target_w, target_h):
        aligned = d
    # If wider composite (e.g., original + gap + depth vis), grab right-most region.
    elif h == target_h and w >= target_w:
        aligned = d[:, w - target_w : w, :]
    else:
        # Fallback: resize to target.
        aligned = np.asarray(
            Image.fromarray(d).resize((target_w, target_h), Image.BILINEAR), dtype=np.uint8
        )

    # Convert to luminance-based scalar depth proxy.
    # Larger value treated as "near" after normalization.
    gray = (
        0.299 * aligned[..., 0].astype(np.float32)
        + 0.587 * aligned[..., 1].astype(np.float32)
        + 0.114 * aligned[..., 2].astype(np.float32)
    )
    return gray


def robust_normalize(x: np.ndarray) -> np.ndarray:
    p1, p99 = np.percentile(x, [1, 99])
    if p99 <= p1:
        p1, p99 = float(x.min()), float(x.max() + 1e-6)
    y = (x - p1) / (p99 - p1)
    return np.clip(y, 0.0, 1.0)


def save_mask(mask: np.ndarray, path: Path) -> None:
    Image.fromarray((mask.astype(np.uint8) * 255), mode="L").save(path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True, type=Path)
    ap.add_argument("--depth", required=True, type=Path)
    ap.add_argument("--outdir", required=True, type=Path)
    ap.add_argument("--prefix", default="city_simple_preprocessed", type=str)
    args = ap.parse_args()

    args.outdir.mkdir(parents=True, exist_ok=True)

    rgb = load_rgb(args.image)
    h, w, _ = rgb.shape
    depth_raw = load_depth_aligned(args.depth, w, h)
    depth_n = robust_normalize(depth_raw)

    # Quantiles on normalized depth.
    q20, q33, q40, q50, q60, q66, q80 = np.quantile(depth_n, [0.2, 1 / 3, 0.4, 0.5, 0.6, 2 / 3, 0.8])

    # 3-way bins (far/mid/near)
    t1, t2 = np.quantile(depth_n, [1 / 3, 2 / 3])
    far = depth_n <= t1
    mid = (depth_n > t1) & (depth_n <= t2)
    near = depth_n > t2

    # 5-way bins by quintiles.
    edges5 = np.quantile(depth_n, [0.2, 0.4, 0.6, 0.8])
    labels5 = np.digitize(depth_n, bins=edges5, right=True).astype(np.uint8)  # 0..4

    # Save masks
    far_p = args.outdir / f"{args.prefix}_far_mask.png"
    mid_p = args.outdir / f"{args.prefix}_mid_mask.png"
    near_p = args.outdir / f"{args.prefix}_near_mask.png"
    save_mask(far, far_p)
    save_mask(mid, mid_p)
    save_mask(near, near_p)

    # Save 5-bin label map (0..4, grayscale levels)
    labels5_gray = (labels5 * 63).astype(np.uint8)
    labels5_p = args.outdir / f"{args.prefix}_bins5_labels.png"
    Image.fromarray(labels5_gray, mode="L").save(labels5_p)

    # Colorized 5-bin map
    palette = np.array(
        [
            [49, 54, 149],   # far
            [69, 117, 180],
            [116, 173, 209],
            [171, 217, 233],
            [253, 174, 97],  # near
        ],
        dtype=np.uint8,
    )
    color5 = palette[labels5]
    bins5_color_p = args.outdir / f"{args.prefix}_bins5_color.png"
    Image.fromarray(color5, mode="RGB").save(bins5_color_p)

    # Overlay visualization (blend RGB + color bins)
    alpha = 0.45
    overlay = (rgb.astype(np.float32) * (1.0 - alpha) + color5.astype(np.float32) * alpha).clip(0, 255).astype(np.uint8)
    overlay_p = args.outdir / f"{args.prefix}_bins5_overlay.png"
    Image.fromarray(overlay, mode="RGB").save(overlay_p)

    total = float(h * w)
    area3 = {
        "far": float(far.sum() / total),
        "mid": float(mid.sum() / total),
        "near": float(near.sum() / total),
    }
    area5 = {
        "bin1_far": float((labels5 == 0).sum() / total),
        "bin2": float((labels5 == 1).sum() / total),
        "bin3": float((labels5 == 2).sum() / total),
        "bin4": float((labels5 == 3).sum() / total),
        "bin5_near": float((labels5 == 4).sum() / total),
    }

    summary = {
        "inputs": {
            "image": str(args.image),
            "depth": str(args.depth),
        },
        "resolution": {"width": w, "height": h},
        "depth_alignment": {
            "method": "right_crop_if_wider_else_resize",
            "normalized": "percentile_1_99_clipped",
            "depth_source": "rgb_luminance",
        },
        "quantiles": {
            "q20": float(q20),
            "q33": float(q33),
            "q40": float(q40),
            "q50": float(q50),
            "q60": float(q60),
            "q66": float(q66),
            "q80": float(q80),
            "t1_3bin_q33": float(t1),
            "t2_3bin_q66": float(t2),
            "edges_5bin_q20_q40_q60_q80": [float(x) for x in edges5],
        },
        "area_ratios": {
            "bins3": area3,
            "bins5": area5,
            "sum_bins3": float(sum(area3.values())),
            "sum_bins5": float(sum(area5.values())),
        },
        "outputs": {
            "far_mask": str(far_p),
            "mid_mask": str(mid_p),
            "near_mask": str(near_p),
            "bins5_labels": str(labels5_p),
            "bins5_color": str(bins5_color_p),
            "bins5_overlay": str(overlay_p),
        },
    }

    summary_p = args.outdir / f"{args.prefix}_depth_summary.json"
    summary_p.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(str(summary_p))


if __name__ == "__main__":
    main()
