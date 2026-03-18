# Marble-like -> UE Editable Scene: Practical Architecture (v0.1)

This document defines a pragmatic implementation path using what already exists in this repo:

- style extraction: `scripts/style_language_extractor.py`
- depth partition: `scripts/depth_partition.py`
- scene profile orchestrator: `pipelines/run_full_scene_pipeline.py`
- optional language planner: `pipelines/associate_with_hunyuan.py`
- semantic/detail prototype: `scripts/pipeline_C_oneformer_gdino_v1.py`

Target: convert a single reference image into **UE-editable scene layers** (landscape + semantic masks + instance placements + import manifest), not a one-click photoreal final world.

---

## 1) Pipeline blocks

## Block A — Ingest + normalization
**Input**
- `input_image` (jpg/png)

**Output**
- normalized RGB image (target 1920x1080 for current scripts)
- run directory (`outputs/<run_id>/...`)

**Current implementation**
- handled implicitly inside existing scripts

**Notes**
- Keep a fixed resolution per run; all downstream maps must align.

---

## Block B — Depth prior
**Input**
- RGB image

**Output**
- depth visualization from Depth-Anything V2 (`*.png`)
- depth partitions (3-bin + 5-bin) + summary JSON

**Current implementation**
- `scripts/run_depth_anything.sh`
- `scripts/depth_partition.py`

**Mac command (works locally)**
```bash
cd /Users/dotafs/.openclaw/workspace/p2w
./scripts/run_depth_anything.sh \
  /Users/dotafs/.openclaw/workspace/Depth-Anything/demo_inputs/city_simple_preprocessed.jpg \
  /Users/dotafs/.openclaw/workspace/p2w/outputs/depth_v2_vitl \
  vitl 518

python scripts/depth_partition.py \
  --image /Users/dotafs/.openclaw/workspace/Depth-Anything/demo_inputs/city_simple_preprocessed.jpg \
  --depth /Users/dotafs/.openclaw/workspace/p2w/outputs/depth_v2_vitl/city_simple_preprocessed.png \
  --outdir /Users/dotafs/.openclaw/workspace/p2w/outputs/depth_bins_v1 \
  --prefix city_simple_preprocessed
```

---

## Block C — Style + world intent metadata
**Input**
- RGB image
- depth summary JSON

**Output**
- `style/style_description.json`
- `scene_depth_profile.json`
- optional `hunyuan/world_plan.json`

**Current implementation**
- `pipelines/run_full_scene_pipeline.py`
- optional `pipelines/associate_with_hunyuan.py`

**Mac command (works locally)**
```bash
cd /Users/dotafs/.openclaw/workspace/p2w
source .venv/bin/activate
python pipelines/run_full_scene_pipeline.py \
  --image /Users/dotafs/.openclaw/workspace/Depth-Anything/demo_inputs/city_simple_preprocessed.jpg \
  --depth /Users/dotafs/.openclaw/workspace/p2w/outputs/depth_v2_vitl/city_simple_preprocessed.png \
  --workdir outputs/final_full_pipeline_live
```

---

## Block D — Semantic decomposition (UE layers + detail instances)
**Input**
- RGB image
- depth map

**Output**
- coarse layer masks: building / road / vegetation / sky (`ue_layer_*.png`)
- detail bbox instances (`instances.json`)
- overlay for QA

**Current implementation**
- `scripts/pipeline_C_oneformer_gdino_v1.py` (prototype)
- output example: `outputs/final_C_v1/*`

**Mac command (works locally, CPU fallback)**
```bash
cd /Users/dotafs/.openclaw/workspace
source p2w/.venv/bin/activate
python p2w/scripts/pipeline_C_oneformer_gdino_v1.py
```

**Linux + NVIDIA (recommended for scale/perf)**
- same script, but run with CUDA-enabled PyTorch/Transformers to cut latency.
- **Fallback on Mac/CPU**: keep current script; process one image at a time.

---

## Block E — UE-editable scene package builder (new)
This block is missing in repo and should be implemented next.

**Input**
- `scene_depth_profile.json`
- semantic layer masks (`ue_layer_*.png`)
- instance detections (`instances.json`)
- source image + optional depth bins

**Output (`scene_package_v1/`)**
- `landscape/height_16bit.png` (from normalized depth)
- `layers/building.png`, `road.png`, `vegetation.png`, `sky.png`
- `instances/placements.json` (UE-friendly transform list)
- `materials/material_profile.json` (from style profile)
- `manifest/ue_scene_manifest.json`

**UE target behavior**
- editable Landscape with paintable layers
- instanced props (HISM/ISM friendly) from `placements.json`
- deterministic re-import from manifest

---

## Block F — UE import automation (new)
**Input**
- scene package from Block E

**Output**
- UE level assets imported and organized under `/Game/P2W/<run_id>/...`

**Execution modes**
1. Editor Utility Python script (fastest to iterate)
2. Headless commandlet for CI

**Linux + NVIDIA note**
- UE import itself does not require NVIDIA; geometry generation steps may.
- fallback on Mac: run import in UE Editor manually with generated manifest.

---

## 2) I/O schema contracts (practical)

## 2.1 `scene_depth_profile.json` (already exists)
```json
{
  "version": "1.1",
  "input_image": ".../city.jpg",
  "style_profile": {
    "scene_type": "urban streetscape with prominent architecture",
    "style_adjectives": ["architectural", "structured"],
    "color_palette": [{"hex": "#4f5c70", "proportion": 0.21}]
  },
  "depth_profile": {
    "resolution": {"width": 1920, "height": 1080},
    "quantiles": {"q33": 0.37, "q66": 0.61},
    "area_ratios": {"bins3": {"far": 0.33, "mid": 0.33, "near": 0.34}}
  }
}
```

## 2.2 `instances.json` (prototype output exists)
```json
[
  {
    "class": "window",
    "score": 0.31,
    "bbox": [101, 220, 160, 300],
    "depth_value": 112.4,
    "depth_bin": "mid"
  }
]
```

## 2.3 `ue_scene_manifest.json` (new target)
```json
{
  "version": "0.1",
  "run_id": "2026-03-18_city_simple_preprocessed",
  "source": {
    "image": ".../city_simple_preprocessed.jpg",
    "scene_depth_profile": ".../scene_depth_profile.json",
    "instances": ".../instances.json"
  },
  "landscape": {
    "heightmap": "landscape/height_16bit.png",
    "world_size_m": {"x": 120.0, "y": 120.0, "z": 40.0}
  },
  "layers": [
    {"name": "road", "mask": "layers/road.png"},
    {"name": "building", "mask": "layers/building.png"},
    {"name": "vegetation", "mask": "layers/vegetation.png"}
  ],
  "instances": {
    "placement_file": "instances/placements.json",
    "coord_system": "image_uv_to_world_xy"
  },
  "quality": {
    "min_mask_coverage": 0.005,
    "max_instance_overlap_iou": 0.7
  }
}
```

## 2.4 `placements.json` (new target)
```json
{
  "version": "0.1",
  "items": [
    {
      "id": "window_001",
      "class": "window",
      "asset_tag": "SM_Window_Generic",
      "transform": {
        "location": [12.4, -4.1, 6.2],
        "rotation": [0, 90, 0],
        "scale": [1.0, 1.0, 1.0]
      },
      "confidence": 0.31
    }
  ]
}
```

---

## 3) Failure modes and mitigations

1. **Depth polarity/scale inconsistency**
   - Symptom: near/far inverted in generated layout
   - Mitigation: enforce polarity check using known priors (sky mostly far; lower image tends nearer in street scenes), write check result into manifest.

2. **Depth-image misalignment**
   - Symptom: masks shifted vs RGB
   - Mitigation: keep `depth_partition.py` alignment path (`right_crop_if_wider_else_resize`), then record alignment method in metadata.

3. **Over-merged semantic classes**
   - Symptom: `building` swallows road/sidewalk
   - Mitigation: class remap table + minimum connected-component filtering per layer.

4. **Noisy small detections**
   - Symptom: too many tiny window/sign instances
   - Mitigation: threshold on bbox size + score + per-class NMS (already partially done in candidate scripts).

5. **LLM plan drift (optional Hunyuan)**
   - Symptom: verbose but non-actionable keywords
   - Mitigation: treat Hunyuan output as optional hints only; core package derives from deterministic CV outputs.

6. **UE import mismatch**
   - Symptom: wrong world scale/orientation
   - Mitigation: explicit world scale + axis convention in manifest; smoke-test import script with one known image.

7. **Performance bottleneck on Mac CPU**
   - Symptom: long per-image runtime (OneFormer + DINO)
   - Mitigation: keep Mac path for dev/debug; batch/production on Linux+NVIDIA.

8. **License constraints for model weights**
   - Symptom: blocked commercial usage
   - Mitigation: track model/weight license in run metadata; enforce gate before release.

---

## 4) Practical environment split

## Local Mac (today)
Use for:
- pipeline assembly
- schema/manifest development
- single-image QA
- UE import script iteration

## Linux + NVIDIA (recommended for heavy inference)
Use for:
- faster semantic/detail inference
- batch generation
- future mesh/refinement if GPU-heavy models are added

**Fallback rule**: every Linux/GPU step must have a Mac CPU equivalent, even if slower.

---

## 5) Definition of done (for this phase)
A run is complete when all are true:
1. `scene_depth_profile.json` generated
2. `ue_layer_*.png` generated and coverage sanity checks pass
3. `placements.json` + `ue_scene_manifest.json` generated
4. UE import script can recreate an editable scene from manifest
5. Re-run on same input is deterministic enough (layout drift within agreed tolerance)
