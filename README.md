# p2w

**p2w = Photo to World**

Goal: build a practical pipeline from a single image to UE-importable world assets.

## Vision

Input one image, output a usable Unreal Engine scene package:
- geometry (mesh)
- textures/material maps
- semantic tags (objects/regions)
- import metadata for UE

## Phase Plan

1. **Depth First (current first step)**
   - Use Depth-Anything as geometry prior.
2. **Semantic Layer**
   - Add segmentation/detection to label objects (building/road/tree/car/sky...)
3. **Fusion Layer**
   - Merge depth + semantics into `scene_tags.json` and generation constraints.
4. **3D Construction**
   - Mesh generation/refinement + texture projection.
5. **UE Packaging**
   - Export GLB/FBX + UE import presets/checklists.

## Current Status

- ✅ Depth-Anything-V2 integrated as submodule (`third_party/depth-anything-v2`)
- ✅ Local Mac (MPS) run path validated for V2 workflow
- ✅ Demo depth runs completed
- ⏳ Semantic model stack selection in progress
- ⏳ Audit-gated pipeline upgrade in progress

## Repo Structure

```text
p2w/
  README.md
  NOTICE
  docs/
    roadmap.md
    architecture.md
    milestones.md
  third_party/
    depth-anything-v2/   # git submodule
```

## Third-party Integration (Depth-Anything)

```bash
# clone with submodules
git clone --recurse-submodules https://github.com/dotafs2/p2w.git

# if already cloned
cd p2w
git submodule update --init --recursive
```

Depth inference is currently provided by upstream Depth-Anything-V2.
See `NOTICE` and upstream `third_party/depth-anything-v2/LICENSE`.

> Important: in V2, code and model weights have different license terms by model size.
> - Small weights: Apache-2.0
> - Base/Large/Giant weights: CC-BY-NC-4.0 (non-commercial)

## Principles

- Start with reproducible MVP
- Prefer measurable quality gates over hype demos
- Keep legal/compliance explicit (code/model/data/asset licenses)
