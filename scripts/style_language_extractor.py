#!/usr/bin/env python3
"""Generate a general style-language description (JSON + TXT) from one image.

Outputs:
- style_description.json
- style_description.txt
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def luminance(rgb: np.ndarray) -> np.ndarray:
    # rgb shape (..., 3), values in [0, 1]
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def extract_palette(img: Image.Image, n_colors: int = 6) -> list[dict[str, Any]]:
    # Adaptive palette from Pillow (lightweight, no extra deps)
    pal_img = img.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=n_colors)
    palette = pal_img.getpalette()[: n_colors * 3]
    counts = pal_img.getcolors() or []
    total = sum(c for c, _ in counts) or 1

    entries = []
    for count, idx in sorted(counts, reverse=True):
        rgb = tuple(palette[idx * 3 : idx * 3 + 3])
        entries.append(
            {
                "hex": rgb_to_hex(rgb),
                "rgb": list(rgb),
                "proportion": round(count / total, 4),
            }
        )

    # ensure deterministic length
    return entries[:n_colors]


def _basic_stats(arr: np.ndarray) -> dict[str, float]:
    # arr in uint8 RGB
    x = arr.astype(np.float32) / 255.0
    lum = luminance(x)

    # simple "saturation" proxy: channel spread
    sat = np.max(x, axis=2) - np.min(x, axis=2)

    # gradients for structure hints
    gray = lum
    gx = np.abs(np.diff(gray, axis=1))
    gy = np.abs(np.diff(gray, axis=0))
    edge_strength = float((gx.mean() + gy.mean()) / 2.0)
    vertical_bias = float(gx.mean() / (gy.mean() + 1e-6))

    h, w, _ = arr.shape
    top = x[: max(1, h // 3), :, :]

    # rough sky-like pixels in top region
    blueish_top = np.mean((top[..., 2] > top[..., 1]) & (top[..., 2] > top[..., 0]) & (top[..., 2] > 0.45))
    green_ratio = np.mean((x[..., 1] > x[..., 0]) & (x[..., 1] > x[..., 2]) & (x[..., 1] > 0.35))

    warm = np.mean(x[..., 0])
    cool = np.mean(x[..., 2])

    return {
        "brightness": float(lum.mean()),
        "contrast": float(lum.std()),
        "saturation": float(sat.mean()),
        "edge_strength": edge_strength,
        "vertical_bias": vertical_bias,
        "sky_hint": float(blueish_top),
        "green_ratio": float(green_ratio),
        "warmth": float(warm - cool),
    }


def infer_scene_type(stats: dict[str, float]) -> str:
    # Thresholds tuned for lightweight RGB analysis (no heavy model inference)
    urban_like = stats["green_ratio"] < 0.12 and stats["vertical_bias"] > 1.1
    has_sky = stats["sky_hint"] > 0.2
    architectural = stats["edge_strength"] > 0.01 or stats["contrast"] > 0.16

    if urban_like and has_sky and architectural:
        return "urban streetscape with prominent architecture"
    if urban_like and architectural:
        return "built environment / city scene"
    if stats["green_ratio"] > 0.28:
        return "natural landscape with vegetation"
    if has_sky:
        return "open outdoor scene"
    return "mixed outdoor scene"


def style_adjectives(stats: dict[str, float], scene_type: str) -> list[str]:
    words: list[str] = []

    if "urban" in scene_type or "city" in scene_type or "architecture" in scene_type:
        words += ["architectural", "structured", "cinematic"]
    else:
        words += ["atmospheric", "organic"]

    words.append("high-contrast" if stats["contrast"] > 0.19 else "soft-contrast")
    words.append("muted" if stats["saturation"] < 0.23 else "vivid")
    words.append("cool-toned" if stats["warmth"] < -0.02 else "warm-tinted")

    if stats["brightness"] < 0.45:
        words.append("twilight-lit")
    elif stats["brightness"] > 0.65:
        words.append("bright")
    else:
        words.append("balanced-light")

    # dedupe preserve order
    out = []
    for w in words:
        if w not in out:
            out.append(w)
    return out


def mood_words(stats: dict[str, float]) -> list[str]:
    mood = []

    mood.append("calm" if stats["saturation"] < 0.24 else "energetic")
    mood.append("reflective" if stats["brightness"] < 0.5 else "open")
    mood.append("elegant" if stats["edge_strength"] > 0.045 else "gentle")

    if stats["warmth"] < -0.02:
        mood.append("serene")
    else:
        mood.append("inviting")

    return mood


def infer_materials(scene_type: str, stats: dict[str, float]) -> list[str]:
    mats = []

    if "architecture" in scene_type or "city" in scene_type or "built" in scene_type:
        mats += ["stone", "plaster", "concrete", "glass", "metal"]
    else:
        mats += ["wood", "soil", "foliage"]

    if stats["brightness"] < 0.5:
        mats.append("weathered surfaces")

    # dedupe
    out = []
    for m in mats:
        if m not in out:
            out.append(m)
    return out


def build_prompt(scene_type: str, adjectives: list[str], palette: list[dict[str, Any]], moods: list[str], materials: list[str]) -> str:
    palette_text = ", ".join(c["hex"] for c in palette[:5])
    article = "an" if scene_type[:1].lower() in {"a", "e", "i", "o", "u"} else "a"
    return (
        f"Create {article} {scene_type} with a {', '.join(adjectives[:4])} visual style. "
        f"Use a color palette led by {palette_text}. "
        f"Convey a {', '.join(moods[:3])} mood. "
        f"Emphasize believable surface qualities such as {', '.join(materials[:4])}. "
        "Keep the composition readable with strong depth layering, clear foreground-midground-background separation, "
        "and natural lighting transitions."
    )


def analyze_image(image_path: Path) -> dict[str, Any]:
    img = Image.open(image_path).convert("RGB")
    arr = np.array(img)

    stats = _basic_stats(arr)
    scene = infer_scene_type(stats)
    adjectives = style_adjectives(stats, scene)
    palette = extract_palette(img, n_colors=6)
    moods = mood_words(stats)
    materials = infer_materials(scene, stats)
    prompt = build_prompt(scene, adjectives, palette, moods, materials)

    return {
        "input_image": str(image_path),
        "scene_type": scene,
        "style_adjectives": adjectives,
        "color_palette": palette,
        "mood_words": moods,
        "materials": materials,
        "reusable_generic_prompt": prompt,
        "analysis_metrics": {k: round(v, 4) for k, v in stats.items()},
    }


def write_outputs(result: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "style_description.json"
    txt_path = out_dir / "style_description.txt"

    json_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    lines = [
        "STYLE DESCRIPTION",
        "=================",
        f"Input image: {result['input_image']}",
        f"Scene type: {result['scene_type']}",
        "",
        "Style adjectives:",
        "- " + "\n- ".join(result["style_adjectives"]),
        "",
        "Color palette:",
    ]

    for c in result["color_palette"]:
        lines.append(f"- {c['hex']} (rgb={c['rgb']}, proportion={c['proportion']})")

    lines += [
        "",
        "Mood words:",
        "- " + "\n- ".join(result["mood_words"]),
        "",
        "Materials:",
        "- " + "\n- ".join(result["materials"]),
        "",
        "Reusable generic prompt:",
        result["reusable_generic_prompt"],
        "",
        "Analysis metrics:",
    ]

    for k, v in result["analysis_metrics"].items():
        lines.append(f"- {k}: {v}")

    txt_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, txt_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate general style language JSON + TXT from one image")
    parser.add_argument("image", type=Path, help="Input image path")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory")
    args = parser.parse_args()

    result = analyze_image(args.image)
    json_path, txt_path = write_outputs(result, args.out_dir)

    print(f"Wrote: {json_path}")
    print(f"Wrote: {txt_path}")


if __name__ == "__main__":
    main()
