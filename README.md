# compliance_layer_mvp

**在线阅读**：[GitHub](https://github.com/johboby/compliance-layer-mvp) ｜ [Gitee](https://gitee.com/deepcy/compliance-layer-mvp) ｜ [GitCode](https://gitcode.com/a313136031/compliance-layer-mvp)
**详细文档**：[docs/index.md](docs/index.md)

![GitHub](https://img.shields.io/badge/GitHub-johboby-181717?logo=github) ![Gitee](https://img.shields.io/badge/Gitee-deepcy-C71D23?logo=gitee) ![GitCode](https://img.shields.io/badge/GitCode-a313136031-0096FF) ![License](https://img.shields.io/badge/License-MIT-green)


AI 合规执行层 MVP 的**内嵌能力原型**：纯 Python 标准库，无服务、无端口、无数据库、无网络调用。

> ⚠️ 这是机会 6/2 的内嵌能力验证原型，**不是独立产品，也不是认证实现**。不宣称符合任何预计 2027 年才全部定稿的欧盟 AI 法案配套技术标准，不产出可供送检的独立实体。默认策略为 `shadow`：未定稿能力只落记录、不进入对外承诺，随时可关。

## 跑法

```bash
cd /data/workspace
python -m compliance_layer_mvp.demo          # 五步验收，输出 demo_output.json
python -m compliance_layer_mvp.cli wrap "测试文本" --model 6/2-generator-v1 --actor op-0421
python -m compliance_layer_mvp.cli wrap "测试文本" --model m --actor a | python -m compliance_layer_mvp.cli verify
```

## 作为 6/2 主链路的接入方式

```python
from compliance_layer_mvp import wrap_output, verify_output

env = wrap_output(content, model=..., actor=..., key=主产品注入的密钥,
                  mode="shadow")
# env.content 对外交付；env.disclosure / env.provenance / env.policy 回流主产品审计
```

主链路改动仅 1 个调用点。密钥、策略模式、责任主体全部由主产品注入，模块不自建账号、密钥、日志与存储。审计回流主产品既有体系，避免给机械与工业企业再加一层认证壁垒。

## 三项能力

| 模块 | 内容 |
|---|---|
| `disclosure.py` | 人类可读声明 + 机器可读字段，只陈述事实，不做法律判定 |
| `watermark.py` | 不可见零宽标记 + HMAC 签名，可嵌入、可校验、可检出篡改；不承诺抗攻击鲁棒性 |
| `provenance.py` | 三步链式清单（输入摘要 → 生成 → 合规执行），逐条重算校验；只存输入摘要不存原文 |
| `policy.py` | 政策节奏 gating：`shadow` / `enforce` / `off`，标准定稿时改配置不改代码 |

## 策略状态

- `disclosure` → `available`：事实性披露，`shadow` 下即生效
- `provenance` → `partial`：注册数据库与存证细则仍在搭建，只落记录
- `watermark` → `pending_2027`：强依赖预计 2027 定稿的配套标准，只落记录

## 明确不做

独立 SaaS / 控制台 / 账号体系、合规认证判定、法规条文映射、注册数据库对接、跨厂商水印互认、第三方存证、独立商业化。若平台侧原生覆盖三项能力，本模块直接下线，不留独立资产。

## 相关项目

- [decision-ledger-mvp](https://github.com/johboby/decision-ledger-mvp) — 规则版本化 + 例外申请流 + 可回放决策卡
- [evidence-guard-mvp](https://github.com/johboby/evidence-guard-mvp) — 证据锚定的提交前核险，逐字回溯一手依据
- [hybrid-ai-v05](https://github.com/johboby/hybrid-ai-v05) — 混合AI前沿架构落地方案研究与参考实现

## 联系与交流

- **公众号**：揽月界（企业介绍与产品动态）
- **邮箱**：samhoclub@163.com
- **微信**：cy321one
- **博客**：https://johboby.github.io/lanyuejie-blog/
- **问题反馈**：提交 [Issues](https://github.com/johboby/compliance-layer-mvp/issues)，或通过邮箱/微信联系
