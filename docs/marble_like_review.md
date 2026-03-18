# marble_like QA Review (Subagent C)

**Date:** 2026-03-18 (GMT+8)  
**Reviewer stance:** strict  
**Verdict:** **BLOCK**

## Scope checked
1. Markdown docs coherence/actionability (repo docs + multiagent summaries)
2. Smoke test for `pipelines/marble_like_pipeline.py` using existing sample image/depth

---

## 1) Markdown docs review

### Findings

- `outputs/multiagent/summary.md` was incoherent/stale (claimed `a1/a2/a3` dirs missing while they exist now).
  - **Status:** fixed directly in this review pass (file rewritten with stale-warning and pointer to newer judge outputs).

- There is **no dedicated marble-like pipeline usage doc** in `docs/`.
  - `docs/full_pipeline_usage.md` documents `run_full_scene_pipeline.py`, not `marble_like_pipeline.py`.
  - For a new entrypoint, this is insufficiently actionable for handoff/use by others.

- CLI mismatch risk: invocation pattern may be guessed wrong (`--outdir`) while actual flag is `--workdir`.
  - This was observed during review execution (first run failed with unknown arg `--outdir`).
  - Lack of explicit docs makes this likely to recur.

### Doc quality judgment
- General repo docs are readable, but for the **target pipeline under review**, documentation is not yet complete/actionable.

---

## 2) Smoke test result (`pipelines/marble_like_pipeline.py`)

### Inputs used
- Image: `/Users/dotafs/.openclaw/workspace/Depth-Anything/demo_inputs/city_simple_preprocessed.jpg`
- Depth: `/Users/dotafs/.openclaw/workspace/p2w/outputs/depth_v2_vitl/city_simple_preprocessed.png`

### Command (passing run)
```bash
cd /Users/dotafs/.openclaw/workspace/p2w
./.venv/bin/python pipelines/marble_like_pipeline.py \
  --image /Users/dotafs/.openclaw/workspace/Depth-Anything/demo_inputs/city_simple_preprocessed.jpg \
  --depth outputs/depth_v2_vitl/city_simple_preprocessed.png \
  --workdir outputs/smoke_marble_like \
  --skip-hunyuan \
  --python ./.venv/bin/python
```

### Outcome
- **PASS (smoke):** pipeline executes end-to-end without Hunyuan and emits expected artifacts.
- Output root: `outputs/smoke_marble_like/`
- Key artifacts present:
  - `run_summary.json`
  - `scene_depth_profile.json`
  - `world_proxy.json`
  - `ue_scene_plan.json`
  - `scene_layers_placeholders.json`
  - `ue_package_manifest.json`
  - `style/style_description.json`
  - `depth/city_simple_preprocessed_depth_summary.json`

---

## BLOCK reasons (must fix)

1. **Missing dedicated usage doc for marble-like pipeline** (entrypoint exists, docs do not).
2. **Operator error likely due undocumented CLI contract** (`--workdir` vs guessed `--outdir`).

Even with passing smoke, release/readiness is blocked on documentation completeness for reproducible team usage.

---

## Concrete fixes required

### Required (to clear BLOCK)
1. Add `docs/marble_like_pipeline_usage.md` with:
   - exact CLI (all flags + defaults)
   - minimal local smoke command
   - Hunyuan-enabled command + env vars
   - artifact tree and how to validate success
   - common failure cases (missing files, bad flags, missing API key)

2. Link the new doc from `README.md` and/or `docs/full_pipeline_usage.md` so users discover it.

### Optional hardening
3. In `marble_like_pipeline.py`, add compatibility alias `--outdir` -> `--workdir` to reduce footguns.
4. Emit a concise end-of-run checklist in stdout (artifact paths + next-step hint).

---

## Changes applied directly in this QA pass

- Updated: `outputs/multiagent/summary.md`
  - Replaced misleading stale content with explicit stale warning + pointers to latest judge artifacts.
