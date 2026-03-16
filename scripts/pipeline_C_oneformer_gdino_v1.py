#!/usr/bin/env python3
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import torch
from transformers import OneFormerProcessor, OneFormerForUniversalSegmentation, pipeline

ROOT = Path('/Users/dotafs/.openclaw/workspace')
IMG_PATH = ROOT / 'Depth-Anything/demo_inputs/city_simple_preprocessed.jpg'
DEPTH_PATH = ROOT / 'p2w/outputs/depth_v2_vitl/city_simple_preprocessed.png'
OUT = ROOT / 'p2w/outputs/final_C_v1'
OUT.mkdir(parents=True, exist_ok=True)

# 1) Panoptic base (OneFormer)
img = Image.open(IMG_PATH).convert('RGB').resize((1920,1080))
W,H = img.size
processor = OneFormerProcessor.from_pretrained('shi-labs/oneformer_ade20k_swin_tiny')
model = OneFormerForUniversalSegmentation.from_pretrained('shi-labs/oneformer_ade20k_swin_tiny')
inputs = processor(images=img, task_inputs=['panoptic'], return_tensors='pt')
with torch.no_grad():
    outputs = model(**inputs)
res = processor.post_process_panoptic_segmentation(outputs, target_sizes=[(H,W)])[0]
seg = res['segmentation'].cpu().numpy().astype(np.int32)
segments = res['segments_info']
id2label = model.config.id2label

# colorize panoptic map
rng = np.random.default_rng(123)
palette = rng.integers(0,255,size=(20000,3),dtype=np.uint8)
pan_rgb = palette[np.clip(seg,0,palette.shape[0]-1)]
Image.fromarray(pan_rgb).save(OUT/'panoptic_map.png')

# 2) Detail instances (GroundingDINO; small targets)
gdino = pipeline(task='zero-shot-object-detection', model='IDEA-Research/grounding-dino-base', device='cpu')
detail_labels = ['window','door','balcony','traffic sign','street light','fence']
raw = gdino(img, candidate_labels=detail_labels)
raw = [r for r in raw if r['score'] >= 0.12]

def iou(a,b):
    ax1,ay1,ax2,ay2=a; bx1,by1,bx2,by2=b
    ix1,iy1=max(ax1,bx1),max(ay1,by1); ix2,iy2=min(ax2,bx2),min(ay2,by2)
    inter=max(0,ix2-ix1)*max(0,iy2-iy1)
    if inter<=0:return 0.0
    aa=max(1,(ax2-ax1)*(ay2-ay1)); bb=max(1,(bx2-bx1)*(by2-by1))
    return inter/(aa+bb-inter)

instances=[]
for r in sorted(raw,key=lambda x:x['score'], reverse=True):
    b=r['box']; box=[int(b['xmin']),int(b['ymin']),int(b['xmax']),int(b['ymax'])]
    if box[2]-box[0] < 6 or box[3]-box[1] < 6:
        continue
    if any(iou(box, it['bbox'])>0.45 and it['class']==r['label'] for it in instances):
        continue
    instances.append({'class':r['label'],'score':float(r['score']),'bbox':box})
instances = instances[:60]

# 3) depth attributes + UE layers
dep = np.array(Image.open(DEPTH_PATH).convert('L').resize((W,H)),dtype=np.float32)
q1,q2 = np.quantile(dep,[0.33,0.66])
for it in instances:
    x1,y1,x2,y2=it['bbox']
    roi=dep[y1:y2,x1:x2]
    z=float(np.median(roi)) if roi.size else 0.0
    it['depth_value']=z
    it['depth_bin']='far' if z<=q1 else ('mid' if z<=q2 else 'near')

# Build lightweight UE layers from panoptic labels
label_map = np.zeros((H,W), dtype=np.uint8)
layer_defs = {
    'building': ['building','skyscraper','house','tower'],
    'road': ['road','path','sidewalk','street'],
    'vegetation': ['tree','grass','plant','palm'],
    'sky': ['sky','clouds']
}
for seginfo in segments:
    seg_id = int(seginfo['id'])
    cls_id = int(seginfo['label_id'])
    name = id2label.get(cls_id, f'class_{cls_id}').lower()
    for li,(lname,cands) in enumerate(layer_defs.items(), start=1):
        if any(c in name for c in cands):
            label_map[seg==seg_id] = li
            break

for li,lname in enumerate(layer_defs.keys(), start=1):
    mask = (label_map==li).astype(np.uint8)*255
    Image.fromarray(mask, mode='L').save(OUT/f'ue_layer_{lname}.png')

# visual overlay
vis = img.copy()
d = ImageDraw.Draw(vis)
for it in instances:
    x1,y1,x2,y2 = it['bbox']
    col = (120,90,255) if it['depth_bin']=='far' else ((255,190,80) if it['depth_bin']=='mid' else (80,255,160))
    d.rectangle((x1,y1,x2,y2), outline=col, width=2)
    txt=f"{it['class']} {it['score']:.2f} {it['depth_bin']}"
    ty0 = max(0, y1 - 20)
    ty1 = y1 if y1 > ty0 else min(H, ty0 + 1)
    d.rectangle((x1, ty0, min(W, x1 + 260), ty1), fill=(0,0,0))
    d.text((x1+3, max(0, ty1 - 17)), txt, fill=(255,255,255))
vis.save(OUT/'instances_overlay.png')

summary={
    'pipeline':'C_oneformer_gdino_depth_v1',
    'counts':{'panoptic_segments':len(segments),'detail_instances':len(instances)},
    'artifacts':{
        'panoptic_map':str(OUT/'panoptic_map.png'),
        'instances_overlay':str(OUT/'instances_overlay.png'),
        'instances_json':str(OUT/'instances.json'),
        'ue_layers':[str(OUT/f'ue_layer_{k}.png') for k in layer_defs.keys()]
    }
}
(OUT/'instances.json').write_text(json.dumps(instances,indent=2),encoding='utf-8')
(OUT/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False))
