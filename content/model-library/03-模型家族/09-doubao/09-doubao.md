---
title: "09 · Doubao / Seed"
category: "模型库"
tags: ["Doubao", "Seed", "家族导读"]
published: false
excerpt: "字节跳动豆包 / Seed 家族 8 个模型目录的导读与成员清单."
---
# Doubao / Seed

字节跳动的模型线有两块牌子：对内的研发主体是 Seed，对外的产品名是豆包（Doubao）。本库 8 个目录里两批材料都有，读的时候按 Seed 的技术线串起来更清楚。

技术线的骨架是 MoE 加自研组件：Doubao-1.5-pro 的产品页交代了 MoE 稀疏度 Scaling Law、参数动态调整、四象限推理系统、自研 Doubao ViT 和 Speech2Speech 语音框架，信息量超过不少技术报告。之后的 Seed1.5-Thinking（arXiv 上叫 Seed-Thinking-v1.5）把 RL Scaling 的配方公开，Seed1.5-VL 补视觉。2026 年的 Seed2.0 是 78 页的正式模型卡，引言里把全家点了一遍：通用模型、多模态、开源的 Seed-OSS、代码、扩散语言模型、形式化证明；Seed2.1 自称家族转折点，把复杂生产需求排到流量驱动的通用使用之前，分 Turbo 与 Pro 两个变体。Seed-OSS-36B 是这条线唯一开源权重的一档。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [Seed 门户首页](doubao/doubao-analysis.md) | ByteDance Seed 英文门户抓取，看近期博客与产品入口用 |
| [Doubao-1.5-lite](lite/lite-analysis.md) | 1.5 代轻量档（2025-01），火山引擎发布稿，正文一段加一张柱状图 |
| [Doubao-1.5-pro](pro/pro-analysis.md) | 1.5 代旗舰产品页（2025-01）：MoE 稀疏度 Scaling Law、Doubao ViT、语音框架 |
| [Seed1.5-Thinking](seed-1-5-thinking/seed-1-5-thinking-analysis.md) | RL Scaling 技术报告（2025-04，有原文），VAPO / DAPO 前作脉络 |
| [Seed1.5-VL](seed-1-5-vl/seed-1-5-vl-analysis.md) | 视觉技术报告（2025-05）：2.4B Doubao ViT，原生动态分辨率 |
| [Seed-OSS-36B](seed-oss/seed-oss-analysis.md) | 家族唯一开源权重（2025-08），模型卡形式，技术报告标注 Coming Soon |
| [Seed2.0](seed-2-0/seed-2-0-analysis.md) | 78 页模型卡（2026-02），分 Pro / Lite 等档，家族全景引言 |
| [Seed2.1](seed-2-1/seed-2-1-analysis.md) | 73 页模型卡：Agentic Intelligence for Productivity，Turbo 与 Pro 两变体 |
