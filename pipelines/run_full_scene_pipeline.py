#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

ROOT = Path('/Users/dotafs/.openclaw/workspace/p2w')


def run(cmd: list[str], cwd: Path = ROOT):
    print('+', ' '.join(cmd))
    subprocess.run(cmd, cwd=str(cwd), check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', required=True)
    ap.add_argument('--depth', required=True)
    ap.add_argument('--workdir', default='outputs/final_full_pipeline')
    ap.add_argument('--skip-hunyuan', action='store_true')
    args = ap.parse_args()

    out = ROOT / args.workdir
    out.mkdir(parents=True, exist_ok=True)

    style_dir = out / 'style'
    depth_dir = out / 'depth'
    style_dir.mkdir(exist_ok=True)
    depth_dir.mkdir(exist_ok=True)

    # 1) style
    run([
        'python', 'scripts/style_language_extractor.py',
        args.image,
        '--out-dir', str(style_dir),
    ])

    # 2) depth
    run([
        'python', 'scripts/depth_partition.py',
        '--image', args.image,
        '--depth', args.depth,
        '--outdir', str(depth_dir),
        '--prefix', Path(args.image).stem,
    ])

    style_json = style_dir / 'style_description.json'
    depth_json = depth_dir / f'{Path(args.image).stem}_depth_summary.json'

    merged = {
        'version': '1.1',
        'input_image': args.image,
        'style_profile': json.loads(style_json.read_text(encoding='utf-8')),
        'depth_profile': json.loads(depth_json.read_text(encoding='utf-8')),
    }
    merged_path = out / 'scene_depth_profile.json'
    merged_path.write_text(json.dumps(merged, indent=2, ensure_ascii=False), encoding='utf-8')

    # 3) hunyuan associations (optional)
    hunyuan_done = False
    if not args.skip_hunyuan and os.getenv('HUNYUAN_API_KEY'):
        hdir = out / 'hunyuan'
        hdir.mkdir(exist_ok=True)
        run([
            'python', 'pipelines/associate_with_hunyuan.py',
            '--input', str(merged_path),
            '--outdir', str(hdir),
        ])
        hunyuan_done = True

    summary = {
        'scene_depth_profile': str(merged_path),
        'style_dir': str(style_dir),
        'depth_dir': str(depth_dir),
        'hunyuan_enabled': hunyuan_done,
    }
    (out / 'run_summary.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
