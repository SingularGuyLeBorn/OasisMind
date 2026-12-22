---
title: "03 · Qwen"
category: "模型库"
tags: ["Qwen", "家族导读"]
published: false
excerpt: "Qwen 家族 17 个模型目录的导读与成员清单."
---
# Qwen

Qwen（阿里通义）是本库收录最完整的开源家族之一，17 个目录从 2023 年 9 月的初代一直排到 Qwen3.8。它的特点是把「全家桶」策略执行得最彻底：每一代都同时交多档 Dense 加 MoE，再沿模态和任务横向展开 Coder、Math、VL、Audio 各条支线。

主线读起来很清楚：初代靠中英语料和大词表站稳开源榜；Qwen2 完成底座换代，首次交出 57B-A14B 的 MoE 档；Qwen2.5 骨架不变、数据上台阶；Qwen3 把 thinking 与 non-thinking 合并进同一模型，旗舰 235B-A22B；Qwen3-Next 另开一条架构线（Gated DeltaNet 混合注意力，80B-A3B），之后的 Qwen3.5、Qwen3.8-Max 都建立在这个新骨架上；Qwen3.8-Flash-Next 则用 GDN、QSA、Gated Residual 加 Muon，把每 token 激活压到 6B，用约 1/9 的训练 FLOPs 追上上一代旗舰的大部分基准。

需要注意材料厚度的差异：Qwen3 及以前是完整技术报告；Qwen3.5 之后的几代（3.6、3.7、3.8）多为发布博客或模型卡，架构与训练细节公开得越来越少，解析稿会明确标出哪些是公开表能支撑的结论。Gated DeltaNet、线性注意力这些机制的推导在 llm-guide 有专篇。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [Qwen](qwen/qwen-analysis.md) | 初代报告（2023-09），中英语料加约 152K 词表，靠组合工程站稳开源榜 |
| [Qwen2](qwen2/qwen2-analysis.md) | 底座换代（2024-07）：四档 Dense 加首档 MoE 57B-A14B |
| [Qwen2-VL](qwen2-vl/qwen2-vl-analysis.md) | 视觉线换代（2024-09）：ViT 换 2D-RoPE 支持原生分辨率，语言侧上 M-RoPE |
| [Qwen2-Audio](qwen2-audio/qwen2-audio-analysis.md) | 8.2B 音频语言模型（2024-07），音频编码器接 decoder-only |
| [Qwen2.5](qwen2-5/qwen2-5-analysis.md) | 骨架不变数据升级（2024-12），旗舰 72B 的 MATH 与代码大幅抬升 |
| [Qwen2.5-Coder](qwen2-5-coder/qwen2-5-coder-analysis.md) | 六档代码模型（2024-09），0.5B 到 32B 各有 Base 与 Instruct |
| [Qwen2.5-Math](qwen2-5-math/qwen2-5-math-analysis.md) | 数学专线（2024-09），无新架构，靠自我改进的数据闭环 |
| [Qwen2.5-VL](qwen2-5-vl/qwen2-5-vl-analysis.md) | ViT 从零训练加窗口注意力（2025-02），计算量随 patch 数近似线性 |
| [Qwen3](qwen3/qwen3-analysis.md) | 6 档 Dense 加 2 档 MoE（2025-05），旗舰 235B-A22B，thinking 合一 |
| [Qwen3-2507](qwen3-2507/qwen3-2507-analysis.md) | 235B 的 non-thinking 新版（2025-07），模型卡形式，含 1M 上下文部署说明 |
| [Qwen3-Next](qwen3-next/qwen3-next-analysis.md) | 新架构线首发 80B-A3B（2025-09），Gated DeltaNet 混合注意力 |
| [Qwen3-VL](qwen3-vl/qwen3-vl-analysis.md) | 视觉旗舰接到 Qwen3 底盘（2025-11），不再从零训整套 ViT |
| [Qwen3.5](qwen3-5/qwen3-5-analysis.md) | 397B-A17B 开源首发（2026-02），基于 Qwen3-Next 骨架的原生视觉语言模型 |
| [Qwen3.6](qwen3-6/qwen3-6-analysis.md) | 35B-A3B 与 27B 两档（2026-04），只有发布博客和评测表 |
| [Qwen3.7-Max](qwen3-7/qwen3-7-analysis.md) | 仅 API 提供（2026），模型卡加 41 行对照表，无权重 |
| [Qwen3.8-Max](qwen3-8/qwen3-8-analysis.md) | Qwen3.5 骨架放大到 2.4T 总参 95B 激活（2026-08），首个开放权重的 Max 档 |
| [Qwen3.8-Flash-Next](qwen3-8-flash-next/qwen3-8-flash-next-analysis.md) | 125B-A6B 架构报告（2026-08），GDN + QSA + Muon，约 1/9 训练 FLOPs 追平上代旗舰多数基准 |
