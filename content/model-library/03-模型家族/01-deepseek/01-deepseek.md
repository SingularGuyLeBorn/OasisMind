---
title: "01 · DeepSeek"
category: "模型库"
tags: ["DeepSeek", "家族导读"]
published: false
excerpt: "DeepSeek 家族 16 个模型目录的导读与成员清单."
---
# DeepSeek

DeepSeek（深度求索）的材料在本库里有 16 个目录，时间从 2024 年初的第一份底座报告一直排到 2026 年的 V4.1。读这个家族，建议把主线和支线分开：主线是通用底座 V2 → V3 → V3.1 → V3.2 → V4，每一次换代都在压每 token 的算力与 KV cache；支线有三条，数学与推理（Math、R1）、定理证明（Prover）、统一多模态（Janus）。

主线里最值得先读的是 V3 和 R1。V3 把 MoE 做到 671B 总参、37B 激活，MLA、无辅助损失的负载均衡、多 token 预测、FP8 训练都在这一份报告里汇合；R1 则回答了「长推理能不能纯靠 RL 长出来」，GRPO 算法在这条线上从 Math 一路用到 R1。V4 把注意力换成沿序列维压缩的 CSA/HCA 混合结构，残差换 mHC，优化器换 Muon，目标是让 1M 上下文在训练和推理两侧都撑得住。

MLA、GRPO、无辅助损失负载均衡这些机制的推导在 [llm-guide](../../../LargeLanguageModelGuide/llm-guide.md) 里单独成篇；稀疏注意力的来龙去脉另有 SparseAttention 库。本库各目录的解析稿负责讲清「这一代具体选了什么参数」，需要推导时会链过去。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [DeepSeek LLM](deepseek/deepseek-analysis.md) | 家族第一份通用底座报告（2024-01），Dense 架构，配方基本对齐 LLaMA |
| [DeepSeek-Coder](deepseek-coder/deepseek-coder-analysis.md) | 代码线起点（2024-01），补开源代码模型与 GPT-3.5/4 之间的落差 |
| [DeepSeek-Coder-V2](deepseek-coder-v2/deepseek-coder-v2-analysis.md) | 代码线换上 MoE 底座（2024-06），对标当时的 GPT-4-Turbo 档 |
| [Janus](deepseek-janus/deepseek-janus-analysis.md) | 1.3B 统一多模态（2024-10），理解与生成共用一个自回归 Transformer |
| [Janus-Pro](deepseek-janus-pro/deepseek-janus-pro-analysis.md) | Janus 的规模化升级（2025-01），理解与生成两条视觉通路不变 |
| [DeepSeekMath](deepseek-math/deepseek-math-analysis.md) | GRPO 的出处（2024-02），报告主体其实是数学数据工程 |
| [DeepSeek-Prover](deepseek-prover/deepseek-prover-analysis.md) | Lean 4 定理证明（2024-05），靠大规模合成数据 |
| [DeepSeek-Prover-V1.5](deepseek-prover-v1-5/deepseek-prover-v1-5-analysis.md) | 把证明助手反馈接进 RL 与 MCTS（2024-08，后收入 ICLR 2025） |
| [DeepSeek-R1](deepseek-r1/deepseek-r1-analysis.md) | 纯 RL 激发长推理（2025-01），家族影响力最大的一份报告 |
| [DeepSeek-V2](deepseek-v2/deepseek-v2-analysis.md) | 236B 总参 21B 激活 MoE（2024-05），MLA 首次亮相，主打训练推理成本 |
| [DeepSeek-V3](deepseek-v3/deepseek-v3-analysis.md) | 671B 总参 37B 激活（2024-12），MLA + 无辅助损失负载均衡 + MTP + FP8 |
| [DeepSeek-V3.1](deepseek-v3-1/deepseek-v3-1-analysis.md) | 混合推理开关（2025-08），Base 追加 840B token，换 UE8M0 FP8 格式 |
| [DeepSeek-V3.1-Terminus](deepseek-v3-1-terminus/deepseek-v3-1-terminus-analysis.md) | V3.1 的修正版（2025-09），处理用户反馈的问题 |
| [DeepSeek-V3.2](deepseek-v3-2/deepseek-v3-2-analysis.md) | 通过继续训练加入 DeepSeek Sparse Attention（2025-12），其余结构不动 |
| [DeepSeek-V4](deepseek-v4/deepseek-v4-analysis.md) | CSA/HCA 混合注意力 + mHC 残差 + Muon（2026），1M 上下文，Pro 档 1.6T 总参 |
| [DeepSeek-V4.1-Flash](deepseek-v4-1-flash/deepseek-v4-1-flash-analysis.md) | 因果 encoder-decoder + 跨层复用 CSA2（2026），每 token global KV 压到 890 字节 |

其中 `deepseek-v3-1-terminus` 另有 MinerU 原文转写 `<slug>.md`，其余目录为对照译稿加解析两件套。
