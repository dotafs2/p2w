# 2-Week Implementation Plan (Marble-like -> UE Editable Scene)

Scope: build a practical v0 path from single image to UE-editable scene package.

Assumptions:
- Start from existing repo outputs and scripts.
- Prioritize reproducibility + UE editability over visual perfection.
- Mac path must remain usable; Linux+NVIDIA is optional acceleration.

---

## Day 1 — Baseline reproduction and artifact inventory
- Re-run current style+depth pipeline.
- Re-run candidate C semantic pipeline.
- Freeze one reference sample as golden test.

Commands (Mac):
```bash
cd /Users/dotafs/.openclaw/workspace/p2w
source .venv/bin/activate
python pipelines/run_full_scene_pipeline.py \
  --image /Users/dotafs/.openclaw/workspace/Depth-Anything/demo_inputs/city_simple_preprocessed.jpg \
  --depth /Users/dotafs/.openclaw/workspace/p2w/outputs/depth_v2_vitl/city_simple_preprocessed.png \
  --workdir outputs/final_full_pipeline_live

cd /Users/dotafs/.openclaw/workspace
python p2w/scripts/pipeline_C_oneformer_gdino_v1.py
```
Deliverable:
- `outputs/final_full_pipeline_live/*`
- `outputs/final_C_v1/*` confirmed reproducible.

## Day 2 — Define scene package schemas
- Finalize JSON schema drafts for:
  - `ue_scene_manifest.json`
  - `placements.json`
  - `layer_stats.json`
- Add schema validation script (`scripts/validate_scene_package.py`).

Deliverable:
- schema files in `schemas/`
- validation CLI returns pass/fail.

## Day 3 — Build deterministic package assembler (v1)
- Implement `pipelines/build_ue_scene_package.py`.
- Inputs: existing outputs (`scene_depth_profile`, `ue_layer_*.png`, `instances.json`).
- Outputs: `scene_package_v1/` folder structure + manifest.

Deliverable:
- first packaged run under `outputs/scene_package_v1/<run_id>/`.

## Day 4 — Heightmap conversion for UE landscape
- Convert normalized depth to UE-ready 16-bit heightmap.
- Add scale controls (`--world-size-x`, `--world-size-y`, `--height-scale-z`).

Commands (target CLI):
```bash
python pipelines/build_ue_scene_package.py \
  --scene-profile outputs/final_full_pipeline_live/scene_depth_profile.json \
  --instances outputs/final_C_v1/instances.json \
  --layers-dir outputs/final_C_v1 \
  --outdir outputs/scene_package_v1/city_simple \
  --world-size-x 120 --world-size-y 120 --height-scale-z 40
```
Deliverable:
- `landscape/height_16bit.png` with metadata in manifest.

## Day 5 — Instance placement mapping
- Map bbox centers to world XY; map depth bin/value to Z.
- Implement simple class->asset_tag mapping table.

Deliverable:
- `instances/placements.json` generated with stable IDs.

## Day 6 — Layer QA gates
- Add mask coverage checks (empty/full mask guard).
- Add overlap conflict checks (road vs building etc.).
- Emit `qa/layer_stats.json` and `qa/issues.json`.

Deliverable:
- package includes machine-readable QA report.

## Day 7 — UE import prototype script
- Implement UE Python script (`tools/ue_import_scene.py`) to:
  - import heightmap/layers
  - create landscape material layer setup
  - place instanced meshes from `placements.json`

Mac local action:
- Run inside UE editor Python console first.

Deliverable:
- one-click import from manifest for golden sample.

## Day 8 — End-to-end dry run + bug fixing
- Run full flow start-to-import once.
- Fix coordinate flips, scale mismatches, naming issues.

Deliverable:
- `docs/e2e_run_log_v1.md` with known issues list.

## Day 9 — Add optional Hunyuan guidance integration
- Read `hunyuan/world_plan.json` if exists.
- Use only constrained fields (material/theme hints), never for geometry truth.

Commands (Mac optional):
```bash
export HUNYUAN_API_KEY=your_key
export HUNYUAN_BASE_URL=https://api.hunyuan.cloud.tencent.com/v1
export HUNYUAN_MODEL=hunyuan-turbos-latest

python pipelines/associate_with_hunyuan.py \
  --input outputs/final_full_pipeline_live/scene_depth_profile.json \
  --outdir outputs/final_full_pipeline_live/hunyuan
```
Deliverable:
- manifest includes optional stylistic directives section.

## Day 10 — Batch runner (3-5 images)
- Implement `pipelines/run_marble_ue_batch.py`.
- Add resumable behavior (skip completed runs).

**Linux+NVIDIA recommended** for this day (speed).
- Fallback on Mac: run serially with same script and lower image count.

Deliverable:
- batch summary with per-image pass/fail.

## Day 11 — Performance and determinism pass
- Measure runtime per block on Mac and (if available) Linux GPU.
- Re-run same image 3x; compare manifest diffs.

Deliverable:
- `docs/perf_and_determinism_v1.md`.

## Day 12 — Failure handling hardening
- Add explicit failure codes for missing artifacts/schema mismatch.
- Add retry wrappers for optional Hunyuan (429/5xx with backoff).

Deliverable:
- non-zero exit codes and actionable logs.

## Day 13 — Documentation and operator UX
- Write practical runbook:
  - local Mac quickstart
  - Linux+NVIDIA acceleration path
  - UE import troubleshooting

Deliverable:
- `docs/marble_ue_runbook.md`.

## Day 14 — Freeze v0.1 and acceptance review
Acceptance checklist:
1. One command to produce package from known input
2. Manifest validates
3. UE import script consumes manifest
4. Scene is editable in UE (landscape paint + movable instances)
5. At least 3 sample scenes pass

Deliverable:
- release candidate tag notes + open issues for v0.2.

---

## Linux+NVIDIA-only steps and fallbacks

- Heavy semantic inference / batch runs: Linux+NVIDIA strongly preferred.
  - Fallback: Mac CPU/MPS single-image runs.
- Any future mesh refinement (if added): likely Linux+NVIDIA.
  - Fallback: skip mesh refinement and ship layer+placement package first.

---

## Daily cadence (practical)
- Morning: implement one block + tests
- Afternoon: run on golden sample
- End of day: update docs + open issues for blockers
