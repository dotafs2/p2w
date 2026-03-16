# Full Pipeline Usage (Style + Depth + Optional Hunyuan)

## One-command run
```bash
cd /Users/dotafs/.openclaw/workspace/p2w
source .venv/bin/activate
python pipelines/run_full_scene_pipeline.py \
  --image /Users/dotafs/.openclaw/workspace/Depth-Anything/demo_inputs/city_simple_preprocessed.jpg \
  --depth /Users/dotafs/.openclaw/workspace/p2w/outputs/depth_v2_vitl/city_simple_preprocessed.png \
  --workdir outputs/final_full_pipeline
```

## Skip Hunyuan stage
```bash
python pipelines/run_full_scene_pipeline.py ... --skip-hunyuan
```

## Enable Hunyuan stage
Set env first:
```bash
export HUNYUAN_API_KEY=your_key
export HUNYUAN_BASE_URL=https://api.hunyuan.cloud.tencent.com/v1
export HUNYUAN_MODEL=hunyuan-turbos-latest
```
Then run without `--skip-hunyuan`.

## Outputs
- `scene_depth_profile.json`
- `run_summary.json`
- `style/style_description.json`
- `style/style_description.txt`
- `depth/*` (3-bin + 5-bin + summary)
- `hunyuan/*` (when enabled)
