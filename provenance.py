"""来源标记 Provenance：链式清单，逐条可重算校验。

只存输入摘要不存原文；不接注册数据库、不做第三方存证、不做证书链。
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

SCHEMA = "mvp.provenance/1"
GENESIS = "sha256:" + "0" * 64


def _canonical(obj: dict) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def _step_hash(step: dict) -> str:
    return "sha256:" + hashlib.sha256(_canonical(step)).hexdigest()


def build_chain(*, model: str, actor: str, ts: str | None = None,
                inputs_digest: str | None = None, content_hash: str,
                disclosure_schema: str, watermark_schema: str,
                policy_state: dict) -> list[dict]:
    """MVP 固定三步链：输入摘要 → 生成 → 合规执行。步数不随标准细节变化。"""
    stamp = ts or datetime.now(timezone.utc).isoformat(timespec="seconds")
    specs = [
        {"step": 1, "type": "input_summary", "ts": stamp, "actor": actor,
         "inputs_digest": inputs_digest or "none", "prev": GENESIS},
        {"step": 2, "type": "generation", "ts": stamp, "actor": actor,
         "model": model, "content_hash": content_hash, "prev": None},
        {"step": 3, "type": "compliance_execution", "ts": stamp, "actor": actor,
         "disclosure_schema": disclosure_schema,
         "watermark_schema": watermark_schema,
         "policy_mode": policy_state.get("mode"),
         "enforced": policy_state.get("enforced"),
         "shadowed": policy_state.get("shadowed"),
         "prev": None},
    ]
    chain = []
    for spec in specs:
        if spec["prev"] is None:
            spec["prev"] = chain[-1]["hash"]
        spec["hash"] = _step_hash({k: v for k, v in spec.items() if k != "hash"})
        chain.append(spec)
    return chain


def verify_chain(chain: list[dict]) -> dict:
    """重算每一步哈希与前驱指针，检出改字段、断链、重排。"""
    result = {"ok": False, "steps": len(chain), "reason": ""}
    if not chain:
        result["reason"] = "empty_chain"
        return result
    prev = GENESIS
    for i, step in enumerate(chain, start=1):
        if step.get("step") != i or step.get("prev") != prev:
            result["reason"] = f"chain_broken_at_{i}"
            return result
        stored = step.get("hash")
        recomputed = _step_hash({k: v for k, v in step.items() if k != "hash"})
        if not stored or stored != recomputed:
            result["reason"] = f"hash_mismatch_at_{i}"
            return result
        prev = stored
    result["ok"] = True
    result["reason"] = "ok"
    return result
