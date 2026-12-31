"""水印 Watermark：确定性、可校验的内容标记（非认证实现）。

MVP 采用「不可见零宽标记 + HMAC 签名」：把载荷按位映射为零宽字符，
校验时重算签名并比对正文哈希。目的是验证「可嵌入、可校验、可检出篡改」，
不宣称满足任何预计 2027 年定稿的配套技术标准，也不承诺抗攻击鲁棒性。
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json

ZERO = "\u200b"          # bit 0
ONE = "\u200c"           # bit 1
START = "\u2060\u2061"   # 起始边界
END = "\u2061\u2060"     # 结束边界
SCHEMA = "mvp.watermark/1"

# 演示用默认密钥；真实接入必须由 6/2 主产品注入，模块不自己管密钥。
DEFAULT_KEY = b"6/2-mvp-demo-key-do-not-use-in-production"


def content_hash(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canonical(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def _sign(payload: dict, key: bytes) -> str:
    return hmac.new(key, _canonical(payload), hashlib.sha256).hexdigest()


def _bits_to_zw(bitstr: str) -> str:
    return "".join(ZERO if b == "0" else ONE for b in bitstr)


def _zw_to_bits(zw: str) -> str:
    return "".join("0" if c == ZERO else "1" for c in zw if c in (ZERO, ONE))


def _bytes_to_bitstr(raw: bytes) -> str:
    return "".join(f"{b:08b}" for b in raw)


def _bitstr_to_bytes(bits: str) -> bytes:
    bits = bits[: len(bits) // 8 * 8]
    return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))


def make_payload(*, model: str, actor: str, ts: str, body: str) -> dict:
    return {
        "schema": SCHEMA,
        "model": model,
        "actor": actor,
        "ts": ts,
        "body_hash": content_hash(body),
    }


def embed(body: str, payload: dict, key: bytes = DEFAULT_KEY) -> str:
    """把带签名的载荷嵌入正文末尾，返回含不可见标记的文本。"""
    envelope = dict(payload)
    envelope["sig"] = _sign(payload, key)
    compact = base64.urlsafe_b64encode(_canonical(envelope)).decode("ascii").rstrip("=")
    token = START + _bits_to_zw(_bytes_to_bitstr(compact.encode("ascii"))) + END
    return body + token


def verify(text: str, key: bytes = DEFAULT_KEY) -> dict:
    """从文本中提取标记并校验；返回逐项结果，不抛异常。"""
    result = {"present": False, "signature_ok": False, "body_intact": False,
              "payload": None, "reason": ""}
    if START not in text or END not in text:
        result["reason"] = "watermark_not_found"
        return result
    result["present"] = True
    head = text.index(START) + len(START)
    tail = text.index(END, head)
    zw = text[head:tail]
    try:
        compact = _bitstr_to_bytes(_zw_to_bits(zw)).decode("ascii")
        envelope = json.loads(base64.urlsafe_b64decode(
            compact + "=" * (-len(compact) % 4)))
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
        result["reason"] = "watermark_corrupted"
        return result
    sig = envelope.pop("sig", None)
    payload = envelope
    if not sig or not hmac.compare_digest(sig, _sign(payload, key)):
        result["reason"] = "signature_mismatch"
        return result
    result["signature_ok"] = True
    result["payload"] = payload
    body = text[:head - len(START)]
    if payload.get("body_hash") != content_hash(body):
        result["reason"] = "body_tampered"
        return result
    result["body_intact"] = True
    result["reason"] = "ok"
    return result


def strip(text: str) -> str:
    """剥离不可见标记，还原纯正文（供主产品按需使用）。"""
    if START in text and END in text:
        head = text.index(START)
        tail = text.index(END, head) + len(END)
        return text[:head] + text[tail:]
    return text
