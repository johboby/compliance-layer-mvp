"""AI 合规执行层 MVP：作为机会 6/2 的内嵌能力，非独立产品、非认证实现。

对外只暴露两个函数：wrap_output / verify_output。
"""
from .api import wrap_output, verify_output, OutputEnvelope, VerifyReport
from .policy import resolve, STANDARDS

__all__ = [
    "wrap_output", "verify_output", "OutputEnvelope", "VerifyReport",
    "resolve", "STANDARDS",
]
__version__ = "0.1.0-mvp"
