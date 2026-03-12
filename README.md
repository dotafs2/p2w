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

- ✅ Depth-Anything set up locally on Mac (MPS available)
- ✅ Demo depth runs completed
- ⏳ Semantic model stack selection in progress
- ⏳ Audit-gated pipeline upgrade in progress

## Repo Structure

```text
p2w/
  README.md
  docs/
    roadmap.md
    architecture.md
    milestones.md
```

## Principles

- Start with reproducible MVP
- Prefer measurable quality gates over hype demos
- Keep legal/compliance explicit (code/model/data/asset licenses)
