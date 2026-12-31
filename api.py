"""统一入口：一次调用产出「内容 + 披露 + 来源清单 + 策略状态」。

主产品 6/2 只需要在输出口调用 wrap_output，不需要理解内部三项能力的实现。
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import disclosure, provenance, watermark
from .policy import resolve


@dataclass
class OutputEnvelope:
    content: str                 # 含可见披露标签 + 不可见水印
    disclosure: dict             # 结构化披露记录
    provenance: list             # 链式来源清单
    policy: dict                 # 本次生效的策略状态

    def to_dict(self) -> dict:
        return {"content": self.content, "disclosure": self.disclosure,
                "provenance": self.provenance, "policy": self.policy}

    @classmethod
    def from_dict(cls, d: dict) -> "OutputEnvelope":
        return cls(content=d["content"], disclosure=d["disclosure"],
                   provenance=d["provenance"], policy=d["policy"])


@dataclass
class VerifyReport:
    ok: bool
    watermark: dict
    provenance: dict
    disclosure_consistent: bool
    reasons: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"ok": self.ok, "watermark": self.watermark,
                "provenance": self.provenance,
                "disclosure_consistent": self.disclosure_consistent,
                "reasons": self.reasons}


def wrap_output(content: str, *, model: str, actor: str,
                inputs_digest: str | None = None,
                mode: str = "shadow", overrides: dict | None = None,
                key: bytes = watermark.DEFAULT_KEY,
                ts: str | None = None) -> OutputEnvelope:
    """在 6/2 主链路输出口调用。密钥、策略、责任主体均由主产品注入。"""
    state = resolve(mode, overrides)
    disc = disclosure.build(model=model, actor=actor, ts=ts)
    stamp = disc["generated_at"]

    labeled = disclosure.visible_label(disc) + "\n" + content
    payload = watermark.make_payload(model=model, actor=actor, ts=stamp,
                                     body=labeled)
    if "watermark" in state["off"]:
        body_out = labeled
        wm_schema = "disabled"
    else:
        body_out = watermark.embed(labeled, payload, key)
        wm_schema = watermark.SCHEMA

    chain = provenance.build_chain(
        model=model, actor=actor, ts=stamp, inputs_digest=inputs_digest,
        content_hash=watermark.content_hash(labeled),
        disclosure_schema=disclosure.SCHEMA, watermark_schema=wm_schema,
        policy_state=state,
    )
    return OutputEnvelope(content=body_out, disclosure=disc,
                          provenance=chain, policy=state)


def verify_output(envelope: OutputEnvelope,
                  key: bytes = watermark.DEFAULT_KEY) -> VerifyReport:
    """重算水印签名与来源链，并交叉核对披露字段，返回逐项结果。"""
    reasons = []
    wm = watermark.verify(envelope.content, key)
    if wm["reason"] != "ok":
        reasons.append("watermark:" + wm["reason"])
    prov = provenance.verify_chain(envelope.provenance)
    if not prov["ok"]:
        reasons.append("provenance:" + prov["reason"])

    disc = envelope.disclosure
    consistent = True
    if wm["payload"]:
        p = wm["payload"]
        consistent &= (p.get("model") == disc.get("model")
                       and p.get("actor") == disc.get("actor")
                       and p.get("ts") == disc.get("generated_at"))
    if envelope.provenance and len(envelope.provenance) >= 2:
        consistent &= envelope.provenance[1].get("model") == disc.get("model")
    if not consistent:
        reasons.append("disclosure:field_mismatch")

    return VerifyReport(ok=not reasons, watermark=wm, provenance=prov,
                        disclosure_consistent=bool(consistent), reasons=reasons)
