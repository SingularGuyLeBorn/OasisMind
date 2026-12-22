---
title: "05 · MiMo"
category: "模型库"
tags: ["MiMo", "家族导读"]
published: false
excerpt: "小米 MiMo 家族 6 个模型目录的导读与成员清单."
---
# MiMo

MiMo 是小米的大模型线，本库收录 6 个目录。这条线的起点问题很具体：2025 年中多数成功的推理 RL 都建在 32B 级底座上，小米先拿从零训的 7B 试水，看数学和代码能不能抬到 o1-mini 档；随后一步跨到大规模 MoE，Flash 档 309B 总参、15B 激活，Pro 档 1.02T 总参、42B 激活，骨架用滑窗加全局注意力的混合结构配 3 层 MTP，70 层里只有 10 层存完整 KV，上下文做到 1M。

最新的 V2.6 把力气放在 Agent RL 上：骨干基本不动，沿 batch、环境、grader 三条轴放大 RL 算力，每步 25K 条轨迹的异步 RL，Pro 档一次 RL 花约 260 万美元，RL 运行日志全部公开。这份报告是观察「RL 规模化到底在 scale 什么」的好样本。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [MiMo 产品站](mimo/mimo-analysis.md) | 官网首页抓取，看产品矩阵与论文墙入口用 |
| [MiMo-7B](mimo-7b/mimo-7b-analysis.md) | 家族第一篇技术报告（2025-05）：从零训 7B 做推理 RL，对标 o1-mini 档 |
| [MiMo-V2-Flash](mimo-v2-flash/mimo-v2-flash-analysis.md) | 跨入大规模 MoE（2026-01）：309B-A15B，27T token 预训练，Hybrid SWA 骨干 |
| [MiMo-V2.5](mimo-v2-5/mimo-v2-5-analysis.md) | 加原生视觉与音频理解（2026-04），310B-A15B，上下文 1M，产品发布页 |
| [MiMo-V2.5-Pro](mimo-v2-5-pro/mimo-v2-5-pro-analysis.md) | 旗舰 1.02T-A42B（2026-04），滑窗与全局混合比从 5:1 改到 6:1 |
| [MiMo-V2.6](mimo-v2-6/mimo-v2-6-analysis.md) | Agent RL 规模化报告（2026）：异步 RL 三轴放大，DeepSWE 从 19.0 涨到 71.9 |
