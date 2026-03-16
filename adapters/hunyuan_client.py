#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import urllib.request
import urllib.error
from typing import Any, Dict, List


class HunyuanClient:
    """Minimal OpenAI-compatible client for Tencent Hunyuan.

    Env:
      - HUNYUAN_API_KEY (required)
      - HUNYUAN_BASE_URL (optional, default: https://api.hunyuan.cloud.tencent.com/v1)
      - HUNYUAN_MODEL (optional, default: hunyuan-turbos-latest)
    """

    def __init__(self, api_key: str | None = None, base_url: str | None = None, model: str | None = None):
        self.api_key = api_key or os.getenv("HUNYUAN_API_KEY", "")
        self.base_url = (base_url or os.getenv("HUNYUAN_BASE_URL", "https://api.hunyuan.cloud.tencent.com/v1")).rstrip("/")
        self.model = model or os.getenv("HUNYUAN_MODEL", "hunyuan-turbos-latest")
        if not self.api_key:
            raise RuntimeError("HUNYUAN_API_KEY is missing")

    def chat_json(self, messages: List[Dict[str, str]], temperature: float = 0.2, top_p: float = 0.9) -> Dict[str, Any]:
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p,
            "extra_body": {"enable_enhancement": True},
            "response_format": {"type": "json_object"},
        }
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", errors="ignore") if hasattr(e, "read") else ""
            raise RuntimeError(f"Hunyuan HTTPError {e.code}: {detail}") from e

        raw = json.loads(body)
        content = raw["choices"][0]["message"]["content"]
        return json.loads(content)
