---
title: "19 · Mistral"
category: "模型库"
tags: ["Mistral", "家族导读"]
published: false
excerpt: "Mistral AI 家族 21 个模型目录的导读与成员清单."
---
# Mistral

Mistral AI 在本库有 21 个目录，是欧洲阵营的主力。材料分两类：少数几份 arXiv 报告，多数是官网发布页和模型卡。两份早期报告最值得细读：Mistral 7B（2023-10）只有 7 页正文，却把 GQA、滑动窗口、词表这些配置写得清清楚楚，是小模型报告的范本；Mixtral 8x7B（2024-01）把 MoE 做进开放权重，名字里的「8」是每层专家数、「7B」是专家形状取自哪个基座，总参其实是 47B、激活 13B，解析稿专门纠正了「8 个 7B 拼成 56B」的误读。

之后的线按尺寸和任务铺开：Large 系列从 2402 到 Large 3（675B-A41B 多模态，3000 张 H200 从零训）；Medium 3 与 3.5 主打「中档价格办大事」；Small 3 / 3.1 / 4 是 24B 档的快速迭代，Small 4（2026-03）把 Magistral 的推理、Pixtral 的多模态、Devstral 的 agentic 合进一个型号。任务线有 Codestral（代码）、Devstral 两代（SWE-Bench 上的 agentic 模型）、Magistral（第一个推理模型，重点是自建异步在线 RL 流水线）、Pixtral（视觉）、NeMo（与 NVIDIA 合作的 12B）。Ministral 3（2026-01）是从 Small 3.1 剪枝加蒸馏出来的 14B / 8B / 3B 三尺寸矩阵，各有 Base、Instruct、Reasoning 三个变体。

读官网发布页时有个实用提醒：多份材料打印时叠着 cookie 弹窗，部分表格只露出几列，解析稿会注明哪些数字是从 PDF 文字层找回的、哪些找不回。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [Mistral 7B](mistral-7b/mistral-7b-analysis.md) | 第一份报告（2023-10，9 页）：GQA + 滑窗 4096，小模型报告范本 |
| [Mixtral 8x7B](mixtral-8x7b/mixtral-8x7b-analysis.md) | 开放权重 MoE（2024-01）：47B 总参 13B 激活，8 专家每层 |
| [Mixtral 8x22B](mixtral-8x22b/mixtral-8x22b-analysis.md) | 更大 MoE 发布页（2024-04）：三张评测表 |
| [Codestral](codestral/codestral-analysis.md) | 第一个代码模型（2024-05）：22B，32K 上下文，80+ 种语言 |
| [Mistral NeMo](nemo-12b/nemo-12b-analysis.md) | 与 NVIDIA 合作的 12B（2024-07，有原文），128K 上下文 |
| [Pixtral 12B](pixtral-12b/pixtral-12b-analysis.md) | 原生多模态（2024-09）：400M 视觉编码器从零训练 |
| [Pixtral Large](pixtral-large/pixtral-large-analysis.md) | 「首个前沿级多模态」（2024-11），文档站模型卡 |
| [Ministral 3B / 8B](ministral-2024/ministral-2024-analysis.md) | 端侧双档（2024-10，有原文），发布博文被弹窗遮去部分表格 |
| [Mistral Large 2402](large-2402/large-2402-analysis.md) | 首个旗舰（2024-02）：32K 上下文，五种语言 |
| [Mistral Large 2 (2407)](large-2407/large-2407-analysis.md) | 123B（2024-07），128K 上下文 |
| [Mistral Large 3](large-3/large-3-analysis.md) | 675B-A41B 多模态（2025-12）：3000 张 H200 从零训，两套参数口径 |
| [Mistral Medium 3](medium-3/medium-3-analysis.md) | 「Medium is the new large」（2025-05）：$0.4 / $2 定价，四张 GPU 起 |
| [Mistral Medium 3.5](medium-3-5/medium-3-5-analysis.md) | 128B 模型卡：概述、特性、三张柱状图，结构从略 |
| [Magistral](magistral/magistral-analysis.md) | 第一个推理模型（2025-06，23 页报告）：自建异步在线 RL 流水线 |
| [Devstral](devstral/devstral-analysis.md) | SWE-Bench Verified 46.8%（2025-05），与 All Hands AI 合作 |
| [Devstral 2](devstral-2/devstral-2-analysis.md) | 123B 稠密加 Small 2 24B（2025-12），配套 Vibe CLI |
| [Mistral Small 3](small-3/small-3-analysis.md) | 24B（2025-01）：定位 80% 生成式任务，主打延迟 |
| [Mistral Small 3.1](small-3-1/small-3-1-analysis.md) | 一页发布稿（2025-03），GPQA 散点图加许可证说明 |
| [Mistral Small 4](small-4/small-4-analysis.md) | 三能力合一（2026-03）：Magistral 推理 + Pixtral 多模态 + Devstral agentic |
| [Ministral 3](ministral-3/ministral-3-analysis.md) | 剪枝蒸馏矩阵（2026-01，14 页报告）：14B / 8B / 3B × Base / Instruct / Reasoning |
| [Mistral 新闻列表](mistral/mistral-analysis.md) | 官网 news 页抓取（有原文），87 篇文章索引 |
