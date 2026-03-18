#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _run(cmd: list[str], cwd: Path = ROOT) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=str(cwd), check=True)


def _safe_load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _list_or_empty(x: Any) -> list[Any]:
    return x if isinstance(x, list) else []


def _build_layers(depth_profile: dict[str, Any], style_profile: dict[str, Any]) -> dict[str, Any]:
    bins3 = depth_profile.get("area_ratios", {}).get("bins3", {})

    sky_hex = "#8aa6d9"
    palette = _list_or_empty(style_profile.get("color_palette"))
    if palette:
        sky_hex = palette[0].get("hex", sky_hex)

    return {
        "foreground": {
            "intent": "closest readable silhouettes and hero props",
            "depth_hint": "near",
            "coverage_ratio": round(float(bins3.get("near", 0.33)), 4),
            "placeholder_assets": ["hero_prop_a", "hero_prop_b", "decal_cluster_a"],
            "placement_notes": "Reserve lower frame area and leading lines for interaction/readability.",
        },
        "midground": {
            "intent": "primary architecture and traversal space",
            "depth_hint": "mid",
            "coverage_ratio": round(float(bins3.get("mid", 0.34)), 4),
            "placeholder_assets": ["building_blockout_a", "road_segment_a", "fence_cluster_a"],
            "placement_notes": "Keep occlusion rhythm and playable corridors.",
        },
        "background": {
            "intent": "skyline and distant massing",
            "depth_hint": "far",
            "coverage_ratio": round(float(bins3.get("far", 0.33)), 4),
            "placeholder_assets": ["skyline_card_a", "mountain_or_tower_card_a"],
            "placement_notes": "Use reduced detail density and atmospheric perspective.",
        },
        "sky": {
            "intent": "global ambience and horizon",
            "suggested_color": sky_hex,
            "placeholder_assets": ["sky_dome_default"],
            "placement_notes": "Drive mood via skylight + directional key light.",
        },
    }


def _build_world_proxy(image: str, depth: str, scene_depth_profile: dict[str, Any], hunyuan: dict[str, Any]) -> dict[str, Any]:
    style = scene_depth_profile.get("style_profile", {})
    depth_p = scene_depth_profile.get("depth_profile", {})

    associations = hunyuan.get("associations", {}) if isinstance(hunyuan, dict) else {}
    world_plan = hunyuan.get("world_plan", {}) if isinstance(hunyuan, dict) else {}

    return {
        "version": "0.1.0",
        "created_at": _utc_now_iso(),
        "inputs": {
            "image": image,
            "depth": depth,
        },
        "scene_summary": {
            "scene_type": style.get("scene_type", "unknown"),
            "style_adjectives": _list_or_empty(style.get("style_adjectives")),
            "mood_words": _list_or_empty(style.get("mood_words")),
            "materials": _list_or_empty(style.get("materials")),
        },
        "depth_partition": {
            "quantiles": depth_p.get("quantiles", {}),
            "area_ratios": depth_p.get("area_ratios", {}),
        },
        "generation_signals": {
            "reusable_prompt": style.get("reusable_generic_prompt", ""),
            "environment_keywords": _list_or_empty(associations.get("environment_keywords")),
            "asset_keywords": _list_or_empty(associations.get("asset_keywords")),
            "lighting_keywords": _list_or_empty(associations.get("lighting_keywords")),
            "camera_keywords": _list_or_empty(associations.get("camera_keywords")),
            "composition_rules": _list_or_empty(associations.get("composition_rules")),
            "negative_keywords": _list_or_empty(associations.get("negative_keywords")),
        },
        "world_plan": {
            "theme": world_plan.get("theme", "marble-like scene scaffold"),
            "priority_layers": _list_or_empty(world_plan.get("priority_layers")) or ["foreground", "midground", "background"],
            "material_focus": _list_or_empty(world_plan.get("material_focus")),
            "placement_hints": _list_or_empty(world_plan.get("placement_hints")),
        },
    }


def _build_ue_scene_plan(world_proxy: dict[str, Any], layers: dict[str, Any], output_root: Path) -> dict[str, Any]:
    summary = world_proxy.get("scene_summary", {})
    signals = world_proxy.get("generation_signals", {})
    world_plan = world_proxy.get("world_plan", {})

    level_name = "LV_MarbleLike_Auto"
    return {
        "version": "0.1.0",
        "created_at": _utc_now_iso(),
        "target": {
            "engine": "Unreal Engine 5.x",
            "units": "centimeters",
            "up_axis": "Z",
            "level_name": level_name,
        },
        "scene": {
            "theme": world_plan.get("theme", "marble-like scene scaffold"),
            "scene_type": summary.get("scene_type", "unknown"),
            "style_adjectives": _list_or_empty(summary.get("style_adjectives")),
            "mood": _list_or_empty(summary.get("mood_words")),
            "prompt_seed": signals.get("reusable_prompt", ""),
        },
        "layers": layers,
        "lighting_setup": {
            "directional_light": {"enabled": True, "intensity_lux": 45000, "angle_deg": 35},
            "skylight": {"enabled": True, "source": "captured_scene"},
            "exponential_height_fog": {"enabled": True, "density": 0.015},
            "post_process_volume": {"enabled": True, "exposure": "auto"},
            "keywords": _list_or_empty(signals.get("lighting_keywords")),
        },
        "camera_setup": {
            "primary": {"focal_length_mm": 35, "height_cm": 170, "pitch_deg": -3},
            "keywords": _list_or_empty(signals.get("camera_keywords")),
            "composition_rules": _list_or_empty(signals.get("composition_rules")),
        },
        "asset_packaging": {
            "staging_root": str(output_root / "ue_package"),
            "folders": [
                "Content/MarbleLike/Materials",
                "Content/MarbleLike/Meshes",
                "Content/MarbleLike/Textures",
                "Content/MarbleLike/Blueprints",
            ],
            "manifest_file": "ue_package_manifest.json",
        },
        "notes": [
            "This is a scaffold plan; replace placeholders with project assets.",
            "Depth bins are used as spatial priors only.",
        ],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Run marble-like scaffold pipeline (style + depth + optional hunyuan + UE-oriented package)")
    ap.add_argument("--image", required=True, help="Input RGB image path")
    ap.add_argument("--depth", required=True, help="Input depth image path")
    ap.add_argument("--workdir", default="outputs/marble_like_run", help="Output directory (repo-relative by default)")
    ap.add_argument("--skip-hunyuan", action="store_true", help="Skip Hunyuan association stage")
    ap.add_argument("--python", default="python", help="Python executable for child scripts")
    args = ap.parse_args()

    out = Path(args.workdir)
    if not out.is_absolute():
        out = ROOT / out
    out.mkdir(parents=True, exist_ok=True)

    style_dir = out / "style"
    depth_dir = out / "depth"
    hunyuan_dir = out / "hunyuan"
    ue_pkg_dir = out / "ue_package"

    style_dir.mkdir(exist_ok=True)
    depth_dir.mkdir(exist_ok=True)
    ue_pkg_dir.mkdir(exist_ok=True)

    image_stem = Path(args.image).stem

    # 1) style extraction
    style_script = ROOT / "scripts/style_language_extractor.py"
    if style_script.exists():
        _run([args.python, str(style_script), args.image, "--out-dir", str(style_dir)])
    else:
        raise FileNotFoundError(f"Missing required script: {style_script}")

    # 2) depth partition
    depth_script = ROOT / "scripts/depth_partition.py"
    if depth_script.exists():
        _run(
            [
                args.python,
                str(depth_script),
                "--image",
                args.image,
                "--depth",
                args.depth,
                "--outdir",
                str(depth_dir),
                "--prefix",
                image_stem,
            ]
        )
    else:
        raise FileNotFoundError(f"Missing required script: {depth_script}")

    style_json_path = style_dir / "style_description.json"
    depth_json_path = depth_dir / f"{image_stem}_depth_summary.json"

    style_profile = _safe_load_json(style_json_path)
    depth_profile = _safe_load_json(depth_json_path)

    scene_depth_profile = {
        "version": "1.2-marble-like",
        "created_at": _utc_now_iso(),
        "input_image": args.image,
        "input_depth": args.depth,
        "style_profile": style_profile,
        "depth_profile": depth_profile,
    }
    scene_depth_profile_path = out / "scene_depth_profile.json"
    scene_depth_profile_path.write_text(json.dumps(scene_depth_profile, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 3) optional hunyuan associations
    hunyuan_enabled = False
    hunyuan_outputs: dict[str, Any] = {}
    assoc_script = ROOT / "pipelines/associate_with_hunyuan.py"
    if (not args.skip_hunyuan) and assoc_script.exists() and os.getenv("HUNYUAN_API_KEY"):
        hunyuan_dir.mkdir(exist_ok=True)
        _run([args.python, str(assoc_script), "--input", str(scene_depth_profile_path), "--outdir", str(hunyuan_dir)])
        hunyuan_enabled = True
        hunyuan_outputs = {
            "associations": _safe_load_json(hunyuan_dir / "association_keywords.json"),
            "world_plan": _safe_load_json(hunyuan_dir / "world_plan.json"),
        }

    # 4) build UE-oriented scaffold artifacts
    layers = _build_layers(depth_profile=depth_profile, style_profile=style_profile)
    layers_path = out / "scene_layers_placeholders.json"
    layers_path.write_text(json.dumps(layers, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    world_proxy = _build_world_proxy(
        image=args.image,
        depth=args.depth,
        scene_depth_profile=scene_depth_profile,
        hunyuan=hunyuan_outputs,
    )
    world_proxy_path = out / "world_proxy.json"
    world_proxy_path.write_text(json.dumps(world_proxy, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    ue_scene_plan = _build_ue_scene_plan(world_proxy=world_proxy, layers=layers, output_root=out)
    ue_scene_plan_path = out / "ue_scene_plan.json"
    ue_scene_plan_path.write_text(json.dumps(ue_scene_plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    ue_manifest = {
        "version": "0.1.0",
        "created_at": _utc_now_iso(),
        "files": {
            "scene_depth_profile": str(scene_depth_profile_path),
            "world_proxy": str(world_proxy_path),
            "ue_scene_plan": str(ue_scene_plan_path),
            "scene_layers_placeholders": str(layers_path),
        },
        "hunyuan_enabled": hunyuan_enabled,
        "next_steps": [
            "Replace placeholder assets in layers with real project assets.",
            "Import generated textures/meshes into Content/MarbleLike/*.",
            "Create or update level using ue_scene_plan.json as layout guide.",
        ],
    }
    ue_manifest_path = out / "ue_package_manifest.json"
    ue_manifest_path.write_text(json.dumps(ue_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    run_summary = {
        "workdir": str(out),
        "style_script": str(style_script),
        "depth_script": str(depth_script),
        "hunyuan_script": str(assoc_script),
        "hunyuan_enabled": hunyuan_enabled,
        "outputs": {
            "scene_depth_profile": str(scene_depth_profile_path),
            "world_proxy": str(world_proxy_path),
            "ue_scene_plan": str(ue_scene_plan_path),
            "scene_layers_placeholders": str(layers_path),
            "ue_package_manifest": str(ue_manifest_path),
            "style_dir": str(style_dir),
            "depth_dir": str(depth_dir),
            "hunyuan_dir": str(hunyuan_dir) if hunyuan_enabled else None,
            "ue_package_dir": str(ue_pkg_dir),
        },
    }
    run_summary_path = out / "run_summary.json"
    run_summary_path.write_text(json.dumps(run_summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps(run_summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
