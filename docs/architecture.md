# p2w Architecture (v0.1)

## Pipeline

1. Image Ingest
2. Depth Estimation (Depth-Anything)
3. Semantic Understanding (segmentation + detection)
4. Fusion Engine
5. 3D Construction
6. UE Export + Validation

## Core Artifacts

- `depth_map.png` / `depth_raw.npy`
- `semantic_mask.png`
- `detections.json`
- `scene_tags.json`
- `mesh.obj|glb|fbx`
- `ue_import_manifest.json`

## Quality Gates

- License gate
- Reproducibility gate
- UE compatibility gate
- Runtime/perf gate
