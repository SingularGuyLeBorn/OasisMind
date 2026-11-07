---
title: "21 · xAI"
category: "模型库"
tags: ["xAI", "Grok", "家族导读"]
published: false
excerpt: "xAI Grok 家族 14 个模型目录的导读与成员清单."
---
# xAI

xAI 的 Grok 线在本库有 14 个目录。这个家族几乎不发技术报告，材料以产品公告为主，能核对的一般是发布日期、基准图和 API 定价，参数量与训练细节常年不公开。两个例外：Grok-1（2024-03）把 314B 总参、25% 激活的 MoE 权重按 Apache 2.0 放出，是家族唯一一次开源；Grok 4（2025-07）的公告讲了 RL 训练规模、原生工具使用和 Grok 4 Heavy 的做法。

2025 下半年起节奏加快：Grok 4 Fast（2025-09）主打 thinking token 的成本效率，grok-code-fast-1 是编程专项；Grok 4.1（2025-11）调对话风格，自报人类偏好、情商、创意写作、幻觉四类评估。2026 年进入月更：4.5 讲训练硬件与异步 RL，4.6 讲一个月里动了训练流水线的哪几段；4.3 和 4.20 只有 API 规格页（价格、别名、速率限制）。`grok-4-7` 目录目前只有 MinerU 原文转写，还没有译稿和解析。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [Grok-1 开源公告](grok-1/grok-1-analysis.md) | 唯一一次开源（2024-03）：314B 总参 MoE，Apache 2.0 |
| [Grok-1.5V](grok-1-5v/grok-1-5v-analysis.md) | 视觉公告（2024-04）：7 个视觉基准对照加 RealWorldQA |
| [Grok-2 Beta](grok-2/grok-2-analysis.md) | 公告（2024-08）：Chatbot Arena Elo 图加 8 行学术基准 |
| [Grok 3 Beta](grok-3/grok-3-analysis.md) | 公告（2025-02）：推理模式对标 o1 / R1 的条形图 |
| [Grok 4](grok-4/grok-4-analysis.md) | 公告（2025-07）：RL 规模化、原生工具、Heavy 并行推理 |
| [Grok Code Fast 1](grok-code-fast-1/grok-code-fast-1-analysis.md) | 编程专项（2025-08）：定价、TPS、SWE-Bench 自测分 |
| [Grok 4 Fast](grok-4-fast/grok-4-fast-analysis.md) | 成本效率（2025-09）：40% / 98% / 47x 三个数，agentic 搜索六表 |
| [Grok 4.1](grok-4-1/grok-4-1-analysis.md) | 对话风格调优（2025-11）：LMArena 截图与幻觉指标 |
| [Grok 4.3](grok-4-3/grok-4-3-analysis.md) | API 规格页：三档价格与速率限制 |
| [Grok 4.20](grok-4-20/grok-4-20-analysis.md) | API 规格页：15 个别名，区域与速率限制 |
| [Grok 4.5](grok-4-5/grok-4-5-analysis.md) | 公告（2026-07）：训练硬件、异步 RL、80 TPS |
| [Grok 4.6](grok-4-6/grok-4-6-analysis.md) | 公告（2026-08）：补充训练与 SFT 轨迹重生成 |
| [Grok 4.7](grok-4-7/grok-4-7.md) | 目前只有 MinerU 原文转写，没有译稿和解析 |
| [xAI 新闻页](xai/xai-analysis.md) | 官方新闻列表抓取，查发布顺序与标签用 |
