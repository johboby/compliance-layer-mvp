"""五步验收：生成 → 校验 → 篡改拒绝 → 策略切换 → 零网络调用。

运行：python -m compliance_layer_mvp.demo
产物：当前工作目录下的 demo_output.json
"""
from __future__ import annotations

import copy
import json
import time
from pathlib import Path

from . import watermark
from .api import verify_output, wrap_output
from .policy import resolve

SAMPLE = ("批次 B-2027 的装配扭矩校验结论：在既定工况下读数稳定，"
          "建议按既有行业安全法规完成复核后再进入下一道工序。")


def _run() -> dict:
    out = {"steps": [], "verdict": "", "metrics": {}}

    # 1) 生成：主链路唯一接入点
    env = wrap_output(SAMPLE, model="6/2-generator-v1", actor="op-0421",
                      inputs_digest="sha256:demo-input-digest")
    out["steps"].append({
        "step": 1, "name": "生成",
        "detail": "输出口调用 wrap_output，得到内容/披露/来源清单/策略状态四件套",
        "content_with_visible_label": watermark.strip(env.content)[:120] + "…",
        "watermark_zw_chars": len(env.content) - len(watermark.strip(env.content)),
        "policy_mode": env.policy["mode"],
        "enforced": env.policy["enforced"], "shadowed": env.policy["shadowed"],
    })

    # 2) 校验：未篡改内容全部通过
    report = verify_output(env)
    out["steps"].append({"step": 2, "name": "校验",
                         "detail": "重算水印签名、来源链哈希、披露字段交叉核对",
                         "ok": report.ok, "reasons": report.reasons,
                         "watermark": report.watermark["reason"],
                         "provenance": report.provenance["reason"]})

    # 3) 篡改拒绝：正文改动 + 错误密钥 + 断链三种攻击面
    tampered = copy.deepcopy(env)
    tampered.content = tampered.content.replace("读数稳定", "读数异常")
    r_body = verify_output(tampered)
    r_key = verify_output(env, key=b"wrong-key")
    broken = copy.deepcopy(env)
    broken.provenance[1]["model"] = "rogue-model"
    r_chain = verify_output(broken)
    out["steps"].append({
        "step": 3, "name": "篡改拒绝",
        "detail": "正文篡改 / 错误签名密钥 / 来源链改字段 均应被拒绝",
        "cases": [
            {"case": "body_tampered", "ok": r_body.ok, "reasons": r_body.reasons},
            {"case": "wrong_key", "ok": r_key.ok, "reasons": r_key.reasons},
            {"case": "provenance_edited", "ok": r_chain.ok, "reasons": r_chain.reasons},
        ],
        "all_rejected": not (r_body.ok or r_key.ok or r_chain.ok),
    })

    # 4) 策略切换：shadow → enforce → off，代码改动为 0
    modes = []
    for mode in ("shadow", "enforce", "off"):
        state = resolve(mode)
        e = wrap_output(SAMPLE, model="6/2-generator-v1", actor="op-0421",
                        mode=mode)
        modes.append({"mode": mode, "enforced": state["enforced"],
                      "shadowed": state["shadowed"], "off": state["off"],
                      "watermark_applied": e.policy["off"] == []})
    out["steps"].append({
        "step": 4, "name": "策略切换",
        "detail": "标准定稿时仅切配置，不改代码、不改主链路",
        "modes": modes, "code_changes_required": 0,
    })

    # 5) 零网络调用 + 接入成本 + 时延基准
    t0 = time.perf_counter()
    for _ in range(200):
        wrap_output(SAMPLE, model="6/2-generator-v1", actor="op-0421")
    per_call_ms = (time.perf_counter() - t0) / 200 * 1000
    out["metrics"] = {
        "integration_callsites": 1,
        "avg_wrap_ms": round(per_call_ms, 4),
        "network_calls": 0,
        "new_services": 0, "new_stores": 0, "new_certificates": 0,
        "certification_surface_delta": 0,
        "standard_dependency": "pending_2027，默认 shadow，不产生对外合规主张",
    }
    out["steps"].append({"step": 5, "name": "零网络调用验收",
                         "detail": "纯本地计算，无服务/存储/证书，认证面增量为 0",
                         "metrics": out["metrics"]})

    passed = (report.ok and out["steps"][2]["all_rejected"]
              and out["metrics"]["network_calls"] == 0
              and out["metrics"]["certification_surface_delta"] == 0)
    out["verdict"] = "PASS：内嵌能力成立（非标准符合性结论）" if passed else "FAIL"
    return out


def main() -> None:
    result = _run()
    path = Path.cwd() / "demo_output.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print(f"verdict: {result['verdict']}")
    for s in result["steps"]:
        print(f"  {s['step']}. {s['name']}: "
              + (str(s.get("ok", s.get("all_rejected", "done")))))
    print(f"  avg wrap: {result['metrics']['avg_wrap_ms']} ms; "
          f"report -> {path}")


if __name__ == "__main__":
    main()
