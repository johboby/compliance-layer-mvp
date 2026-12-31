"""最小 CLI：用于验证接入成本与可运行性，非独立产品入口。"""
from __future__ import annotations

import argparse
import json
import sys

from .api import OutputEnvelope, verify_output, wrap_output


def _dump(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="compliance-layer-mvp")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_wrap = sub.add_parser("wrap", help="在输出口包一层合规执行")
    p_wrap.add_argument("content")
    p_wrap.add_argument("--model", required=True)
    p_wrap.add_argument("--actor", required=True)
    p_wrap.add_argument("--mode", default="shadow",
                        choices=("shadow", "enforce", "off"))
    p_wrap.add_argument("--inputs-digest")

    p_verify = sub.add_parser("verify", help="校验一个输出信封（从 stdin 读 JSON）")
    p_verify.add_argument("--file", help="信封 JSON 文件，缺省读 stdin")

    args = parser.parse_args(argv)
    if args.cmd == "wrap":
        env = wrap_output(args.content, model=args.model, actor=args.actor,
                          mode=args.mode, inputs_digest=args.inputs_digest)
        _dump(env.to_dict())
        return 0
    if args.cmd == "verify":
        raw = open(args.file, encoding="utf-8").read() if args.file else sys.stdin.read()
        report = verify_output(OutputEnvelope.from_dict(json.loads(raw)))
        _dump(report.to_dict())
        return 0 if report.ok else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
