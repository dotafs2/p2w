#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

from adapters.hunyuan_client import HunyuanClient


SYSTEM_PROMPT = (
    "You are a scene understanding and world-planning assistant. "
    "Return STRICT JSON only. No markdown. "
    "Generate practical, reusable associations for environment creation."
)


def build_user_prompt(scene_depth_profile: dict) -> str:
    schema_hint = {
        "associations": {
            "environment_keywords": ["..."],
            "asset_keywords": ["..."],
            "lighting_keywords": ["..."],
            "camera_keywords": ["..."],
            "composition_rules": ["..."],
            "negative_keywords": ["..."]
        },
        "world_plan": {
            "theme": "...",
            "priority_layers": ["foreground", "midground", "background"],
            "material_focus": ["..."],
            "placement_hints": [
                {
                    "depth_bin": "near|mid|far",
                    "target": "...",
                    "hint": "..."
                }
            ]
        }
    }
    return (
        "Given this scene+depth profile, produce associations and world plan in strict JSON. "
        "Use generic language. Avoid vendor-specific terms.\n\n"
        f"INPUT_JSON=\n{json.dumps(scene_depth_profile, ensure_ascii=False)}\n\n"
        f"OUTPUT_SCHEMA_EXAMPLE=\n{json.dumps(schema_hint, ensure_ascii=False)}"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="scene_depth_profile.json")
    ap.add_argument("--outdir", required=True, help="output directory")
    args = ap.parse_args()

    inp = Path(args.input)
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)

    profile = json.loads(inp.read_text(encoding="utf-8"))

    client = HunyuanClient()
    resp = client.chat_json(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(profile)},
        ]
    )

    association_path = out / "association_keywords.json"
    world_plan_path = out / "world_plan.json"

    association_path.write_text(
        json.dumps(resp.get("associations", {}), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    world_plan_path.write_text(
        json.dumps(resp.get("world_plan", {}), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    merged = dict(profile)
    merged["hunyuan"] = {
        "associations": resp.get("associations", {}),
        "world_plan": resp.get("world_plan", {}),
    }
    (out / "scene_depth_profile_with_hunyuan.json").write_text(
        json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(json.dumps({
        "saved": [
            str(association_path),
            str(world_plan_path),
            str(out / "scene_depth_profile_with_hunyuan.json"),
        ]
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
