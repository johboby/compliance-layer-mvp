"""政策节奏 Gating：能力实现与标准状态解耦。

标准定稿时改配置不改代码、不改主链路，这是本 MVP 对冲政策不确定性的核心。
"""
from __future__ import annotations

# status 反映「对配套技术标准的依赖程度」，不是合规结论。
STANDARDS = {
    "disclosure": {
        "status": "available",
        "note": "事实性披露，可作为主产品既有元数据的补充",
    },
    "provenance": {
        "status": "partial",
        "note": "链式数据结构可参考，注册数据库与存证细则仍在搭建",
    },
    "watermark": {
        "status": "pending_2027",
        "note": "强依赖预计 2027 年全部定稿的配套技术标准，默认只做旁路记录",
    },
}

MODES = ("shadow", "enforce", "off")


def resolve(mode: str = "shadow", overrides: dict | None = None) -> dict:
    """决定每项能力是生效 / 只记录 / 关闭。

    shadow（默认）：available 能力生效，其余只落记录，不进入对外承诺。
    enforce：全部生效，仅在标准落地且主产品确认后使用。
    off：全部关闭，用于政策变化或平台原生覆盖时的快速退出。
    """
    if mode not in MODES:
        raise ValueError(f"unknown policy mode: {mode}")
    overrides = overrides or {}
    effective = {}
    for name, meta in STANDARDS.items():
        effective[name] = overrides.get(name, meta["status"])
    if mode == "off":
        return {"mode": mode, "enforced": [], "shadowed": [], "off": list(STANDARDS),
                "status": effective, "note": "全部旁路，零合规主张"}
    if mode == "enforce":
        return {"mode": mode, "enforced": list(STANDARDS), "shadowed": [],
                "off": [], "status": effective,
                "note": "仅用于标准定稿且主产品确认之后的切换演示"}
    enforced = [n for n, meta in STANDARDS.items()
                if effective[n] == "available"]
    shadowed = [n for n in STANDARDS if n not in enforced]
    return {"mode": mode, "enforced": enforced, "shadowed": shadowed,
            "off": [], "status": effective,
            "note": "未定稿能力只落记录，随时可关，不产生对外合规主张"}
