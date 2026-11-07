---
title: "02 · Kimi"
category: "模型库"
tags: ["Kimi", "家族导读"]
published: false
excerpt: "Kimi 家族 11 个模型目录的导读与成员清单."
---
# Kimi

Kimi（月之暗面 Moonshot）在本库有 11 个目录。这个家族的公开材料有个明显特点：早期几乎不公开模型本体，moonshot-v1 时代只留下平台手册和备案公示；直到 2025 年 1 月的 k1.5 才有第一份完整技术报告，而真正的底座公开要等到 K2。

读这条线可以抓住两次转身。k1.5 把叙事重心放在 RL 上，与 DeepSeek-R1 几乎同期发布，但底座结构一个字没提；K2 反过来，第一次把整套底座摊开：1.04T 总参、32B 激活的 MoE，注意力沿用 MLA，优化器用带 QK-Clip 的 Muon。K2 之后进入快速迭代期：0905 更新开 256k 上下文，K2 Thinking 补上长推理和 INT4 量化感知训练，K2.5 把视觉并回主线，K2.6、K2.7 Code、K2.8 Preview 沿着编程 Agent 方向连续发版。最新的 K3 把预训练规模推到 2.8T 总参、104B 激活，序列、深度、宽度三个方向同时改架构（KDA 与 Gated MLA 混合注意力、Block AttnRes、Stable LatentMoE），原生多模态，上下文 1M。

KDA、Gated MLA、MuonClip 这些机制的推导在 [llm-guide](../../../LargeLanguageModelGuide/llm-guide.md) 与 LLMOptimizers 库里有专篇，本库的解析稿只讲它们在每一代里怎样接进训练流程。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [moonshot-v1](kimi/kimi-analysis.md) | 平台使用手册快照（2024-03），Kimi 对外的最早材料，无技术细节 |
| [Kimi Chat 备案公示](kimi-chat/kimi-chat-analysis.md) | 算法及模型备案信息公示，合规披露而非技术报告 |
| [Kimi k1.5](kimi-k1-5/kimi-k1-5-analysis.md) | 家族第一份完整技术报告（2025-01），叙事重心在 RL，与 R1 同期 |
| [Kimi K2](kimi-k2/kimi-k2-analysis.md) | 首次公开底座（2025-07）：1.04T 总参 32B 激活 MoE，MLA + MuonClip，Agentic 主线 |
| [Kimi K2-0905](kimi-k2-0905/kimi-k2-0905-analysis.md) | 产品通告（2025-09）：上下文开到 256k，支持 Claude Code |
| [Kimi K2.5](kimi-k2-5/kimi-k2-5-analysis.md) | K2.5 技术报告（2026-02），视觉并回主线，开放后训练 checkpoint |
| [Kimi K2.6](kimi-k2-6/kimi-k2-6-analysis.md) | 开源编程方向发版（2026-09），发布博客而非技术报告 |
| [Kimi K2.7 Code](kimi-k2-7-code/kimi-k2-7-code-analysis.md) | 编程向 Agent 模型（2026-09），副标题「为长程软件工程而建」 |
| [Kimi K2.8 Preview](kimi-k2-8-preview/kimi-k2-8-preview-analysis.md) | Kimi Code 更新日志（2026-09），Model ID 不变，客户端无感切换 |
| [Kimi K2 Thinking](kimi-k2-thinking/kimi-k2-thinking-analysis.md) | 思考版（2025-11），交错工具调用 + INT4 QAT，发布博客形式 |
| [Kimi K3](kimi-k3/kimi-k3-analysis.md) | 2.8T 总参 104B 激活（2026-07），KDA/Gated MLA 混合注意力，原生多模态，1M 上下文 |
