# Marble-like Pipeline Usage

This pipeline creates a runnable scaffold that combines existing modules into one flow and emits UE-oriented planning artifacts.

## What it runs

1. `scripts/style_language_extractor.py`
2. `scripts/depth_partition.py`
3. `pipelines/associate_with_hunyuan.py` (optional; only when `HUNYUAN_API_KEY` is set and `--skip-hunyuan` is not used)
4. Internal merge + scaffold generation:
   - `scene_depth_profile.json`
   - `world_proxy.json`
   - `scene_layers_placeholders.json`
   - `ue_scene_plan.json`
   - `ue_package_manifest.json`

## Run

```bash
cd /Users/dotafs/.openclaw/workspace/p2w
source .venv/bin/activate
python pipelines/marble_like_pipeline.py \
  --image /Users/dotafs/.openclaw/workspace/Depth-Anything/demo_inputs/city_simple_preprocessed.jpg \
  --depth /Users/dotafs/.openclaw/workspace/p2w/outputs/depth_v2_vitl/city_simple_preprocessed.png
```

By default, outputs go to:

- `outputs/marble_like_run/`

## Optional flags

- `--workdir outputs/marble_like_run_custom`
- `--skip-hunyuan`
- `--python python3` (if your environment uses `python3`)

## Hunyuan stage (optional)

Enable by setting env vars before running:

```bash
export HUNYUAN_API_KEY=your_key
export HUNYUAN_BASE_URL=https://api.hunyuan.cloud.tencent.com/v1
export HUNYUAN_MODEL=hunyuan-turbos-latest
```

## Output layout

```text
outputs/marble_like_run/
  run_summary.json
  scene_depth_profile.json
  world_proxy.json
  ue_scene_plan.json
  scene_layers_placeholders.json
  ue_package_manifest.json
  style/
    style_description.json
    style_description.txt
  depth/
    *_far_mask.png
    *_mid_mask.png
    *_near_mask.png
    *_bins5_labels.png
    *_bins5_color.png
    *_bins5_overlay.png
    *_depth_summary.json
  hunyuan/               # present when enabled
    association_keywords.json
    world_plan.json
    scene_depth_profile_with_hunyuan.json
  ue_package/
```

## Schemas

- `schemas/world_proxy.schema.json`
- `schemas/ue_scene_plan.schema.json`

These define the expected structure for the two core UE-oriented planning artifacts.
