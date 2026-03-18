# Marble-like -> UE Editable Scene Backlog

Prioritization rules:
- **P0** = required for first usable UE-editable output.
- **P1** = improves quality/reliability significantly.
- **P2** = useful extensions, not needed for v0.1 acceptance.

---

## P0 (must-have)

1. **Scene package builder CLI (`build_ue_scene_package.py`)**
   - Combine existing outputs into one deterministic package.
   - Inputs: `scene_depth_profile.json`, `ue_layer_*.png`, `instances.json`.
   - Outputs: `landscape/`, `layers/`, `instances/`, `manifest/`.

2. **Manifest schema + validation**
   - Add `schemas/ue_scene_manifest.schema.json`.
   - Add CI/local validation command.

3. **Depth -> 16-bit UE heightmap conversion**
   - Deterministic conversion and scale metadata.
   - Record conversion parameters in manifest.

4. **Instance placement transform mapper**
   - Convert image bbox/depth to world transforms.
   - Stable per-instance IDs.

5. **Class-to-layer + class-to-asset mapping tables**
   - Minimal mapping for building/road/vegetation/sky + common detail classes.
   - Version mappings and include in manifest.

6. **UE import automation script (Editor Python first)**
   - Consume manifest and instantiate editable scene assets.
   - Must support re-run/update without manual relinking.

7. **QA gates (hard fail)**
   - Missing artifact checks.
   - Empty/near-empty layer checks.
   - Invalid transform checks (NaN/Inf/out-of-range).

8. **Mac quickstart runbook**
   - Exact commands from clean repo to imported scene.

---

## P1 (important next)

1. **Batch runner + resumable execution**
   - Process multiple images with per-run status.

2. **Performance profile and optimization pass**
   - Measure each block on Mac vs Linux+NVIDIA.
   - Cache model loads where possible.

3. **Determinism checks**
   - Repeat-run diff tool for manifests and placements.

4. **Optional Hunyuan constrained integration**
   - Use for style/material hints only.
   - Add retry/backoff and timeout budget.

5. **Improved semantic post-processing**
   - Connected-component filtering and morphology cleanup.
   - Better separation of road/building boundaries.

6. **UE material presets from style profile**
   - Auto-fill simple scalar/vector params from palette + contrast metrics.

7. **Commandlet mode for CI imports**
   - Headless import validation in build pipeline.

---

## P2 (later)

1. **Mesh/blockout generation from depth + layers**
   - Generate coarse geometry proxies for buildings.

2. **Facade/window procedural synthesis hooks**
   - Replace bbox-only windows with procedural facade grids.

3. **Asset retrieval integration**
   - Match classes to local asset library with similarity scoring.

4. **Interactive correction tool**
   - Human-in-the-loop edits for layers and placements before UE import.

5. **Advanced scene priors by domain**
   - Different heuristics for street / coast / mountain / indoor.

6. **Versioned benchmark set + scoring dashboard**
   - Coverage, instance precision proxy, import success rate.

---

## Dependency map (critical path)

- P0.1 package builder depends on current outputs (already available).
- P0.2 schema validation should land before broad batch runs.
- P0.3 heightmap + P0.4 placements feed directly into P0.6 UE import.
- P1 tasks start after first end-to-end P0 import succeeds.

---

## Suggested issue breakdown (ready to open)

- `P0: implement build_ue_scene_package.py`
- `P0: add ue_scene_manifest.schema.json + validator`
- `P0: add depth_to_height16 utility`
- `P0: add bbox_depth_to_world transform mapper`
- `P0: add UE import python prototype`
- `P0: add QA gate checks and failure codes`
- `P0: write local Mac runbook`
- `P1: add batch runner and resume support`
- `P1: add determinism diff tool`
- `P1: add constrained hunyuan integration`
