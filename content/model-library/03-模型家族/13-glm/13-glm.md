---
title: "13 · GLM"
category: "模型库"
tags: ["GLM", "家族导读"]
published: false
excerpt: "智谱 GLM 家族 18 个模型目录的导读与成员清单."
---
# GLM

GLM（智谱 AI 与清华大学）在本库有 18 个目录，从 2022 年的 GLM-130B 排到 2026 年的 GLM-5.3-Flash。早期材料是三块基石：GLM-130B 是 130B 双语稠密模型（ICLR 2023），ChatGLM-6B 的仓库 README 讲「怎么跑起来」，ChatGLM 家族报告把从 130B 到 GLM-4 All Tools 的谱系收在一篇里。

GLM-4.5（2025-08）把 Agentic、Reasoning、Coding 三项能力并在一起当目标（ARC），是这条线的转折点。之后的节奏明显加快：4.6、4.7 是发布博客，5 代换成完整技术报告（「from Vibe Coding to Agentic Engineering」，MoE 加 DSA 稀疏注意力主干）；5.2 把窗口从 200K 拉到 1M，稀疏注意力的 indexer 改成每 4 层共用一个；5.3 基座不动、提升全部来自后训练，Terminal Bench 3.0 从 4.6 涨到 28.3；5.3-Flash 是系列第一个原生多模态模型，45 层里 34 层是线性注意力、11 层带 IndexPool 稀疏注意力，把每层注意力计算和 KV cache 压到 5.3 的约 1/3 与 1/4.4。支线还有语音（GLM-4-Voice）、视觉（4.5V、4.6V、5V-Turbo）和推理档（GLM-Z1）。

稀疏注意力（DSA、IndexPool）与 SAO、slime 这些机制在本库其他笔记里有专篇，解析稿会在用到时链过去。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [GLM-130B](glm-130b/glm-130b-analysis.md) | 双语 130B 稠密（2022，ICLR 2023）：96 台 DGX-A100，4000 亿 token |
| [ChatGLM-6B](chatglm/chatglm-analysis.md) | 仓库 README（2023）：重心在部署，五页半讲安装与多卡 |
| [ChatGLM 家族报告](glm-4/glm-4-analysis.md) | 从 130B 到 GLM-4 All Tools（2024-07），谱系收在一篇 |
| [GLM-4-Voice](glm-4-voice/glm-4-voice-analysis.md) | 端到端语音对话（2024-12），语音 tokenizer 沿用前作 |
| [GLM-Z1-32B](glm-z1/glm-z1-analysis.md) | 推理档模型卡（2025-04），HF 页面抓取 |
| [GLM-4.5](glm-4-5/glm-4-5-analysis.md) | ARC 三合一目标（2025-08），26 页技术报告 |
| [GLM-4.5V / 4.1V-Thinking](glm-4-5v/glm-4-5v-analysis.md) | 视觉线报告（42 页），正文覆盖三代五个名字 |
| [GLM-4.6](glm-4-6/glm-4-6-analysis.md) | 发布博客（2025-09）：五条改进，无结构细节 |
| [GLM-4.6V](glm-4-6v/glm-4-6v-analysis.md) | 产品博客（2025-12，有原文），技术报告按钮指向 4.5V |
| [GLM-4.7](glm-4-7/glm-4-7-analysis.md) | 发布博客（2025-12）：编程与 HLE 分数，三种思考方式 |
| [GLM 发布列表](glm/glm-analysis.md) | Z.AI 文档站「New Released」页，查发布日期用 |
| [GLM-5](glm-5/glm-5-analysis.md) | 40 页报告（2026-02）：MoE + DSA 主干，Agentic Engineering |
| [GLM-5-Turbo](glm-5-turbo/glm-5-turbo-analysis.md) | 文档站模型页（2026），规格与接入说明 |
| [GLM-5V-Turbo](glm-5v-turbo/glm-5v-turbo-analysis.md) | 原生多模态 Agent 底座报告（2026-05，30 页） |
| [GLM-5.1](glm-5-1/glm-5-1-analysis.md) | HF 模型卡（2026-09）：两段简介加 18 行基准表 |
| [GLM-5.2](glm-5-2/glm-5-2-analysis.md) | 窗口 200K 到 1M（2026-06）：indexer 四层共用，MTP 换拒绝采样加 TV 损失 |
| [GLM-5.3](glm-5-3/glm-5-3-analysis.md) | 基座不动纯后训练（2026-08），Terminal Bench 3.0 从 4.6 到 28.3 |
| [GLM-5.3-Flash](glm-5-3-flash/glm-5-3-flash-analysis.md) | 首个原生多模态（2026-09）：320B-A18B，34 层线性注意力加 11 层 IndexPool |
