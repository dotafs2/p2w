# Hunyuan 自动化接入（p2w）

## 目标
把 `scene_depth_profile.json` 自动转换为：
- `association_keywords.json`
- `world_plan.json`
- `scene_depth_profile_with_hunyuan.json`

## 环境变量
```bash
export HUNYUAN_API_KEY=your_key
# 可选
export HUNYUAN_BASE_URL=https://api.hunyuan.cloud.tencent.com/v1
export HUNYUAN_MODEL=hunyuan-turbos-latest
```

## 运行
```bash
cd /Users/dotafs/.openclaw/workspace/p2w
source .venv/bin/activate
python pipelines/associate_with_hunyuan.py \
  --input outputs/final_style_depth_package/scene_depth_profile.json \
  --outdir outputs/final_style_depth_package/hunyuan
```

## 说明
- 使用混元 OpenAI 兼容接口（chat/completions）。
- 输出采用严格 JSON，便于后续自动化。 
- 建议接入队列与重试（429/5xx）。
