"""披露 Disclosure：人类可读声明 + 机器可读字段。

只陈述事实（AI 参与、模型标识、时间、责任主体），不做「是否需要披露」的法律判定。
"""
from __future__ import annotations

from datetime import datetime, timezone

SCHEMA = "mvp.disclosure/1"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def build(*, model: str, actor: str, ts: str | None = None) -> dict:
    """返回结构化披露记录。ts 由调用方注入以便与来源链共用同一时间戳。"""
    stamp = ts or _now_iso()
    return {
        "schema": SCHEMA,
        "ai_involved": True,
        "model": model,
        "actor": actor,
        "generated_at": stamp,
        # 明确边界：不宣称符合任何待定标准
        "claim": "ai_assisted_output",
        "human_readable": (
            f"本内容由 AI 辅助生成（模型 {model}，责任主体 {actor}，{stamp}）。"
        ),
    }


def visible_label(disclosure: dict) -> str:
    """可见披露标签，随内容一起交付。主产品可覆写样式，这里给最小文本形态。"""
    return f"[AI 辅助生成 · {disclosure['model']} · {disclosure['generated_at']}]"
