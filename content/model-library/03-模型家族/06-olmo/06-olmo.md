---
title: "06 · OLMo"
category: "模型库"
tags: ["OLMo", "家族导读"]
published: false
excerpt: "Ai2 OLMo 家族 8 个模型目录的导读与成员清单."
---
# OLMo

OLMo 是 Allen Institute for AI（Ai2）的全开放模型线：权重、数据、训练代码、日志全部公开，目标是把训练大模型的完整过程变成可复现的科学对象。本库收录 8 个目录，覆盖三代底座加四个专项。

底座主线是 OLMo 1 → 2 → 3：第一代在 1B 与 7B 两档上完成第一次「全栈公开」，语料用同队的 Dolma，对齐借 TÜLU 2 配方；OLMo 2 证明全开放 dense 模型能稳定训完，并靠退火和 RLVR 挤进开权重竞争带；Olmo 3 的 118 页报告把骨架几乎原样继承下来继续推。专项各有分工：OLMoE 把 FFN 切成 64 选 8 的小专家做 MoE 消融教材；Olmo-core 3 是训练系统报告，把 MoE 训练的吞吐做到几乎不随专家数下降；Olmo Hybrid 把 SWA 层整层换成 Gated DeltaNet；Bolmo 则从训好的 Olmo 3 出发，用约 49B token 把子词模型改造成字节级模型。FlexOlmo 探索的是另一种组织方式：各数据拥有者以冻结公共模型为锚独立训练专家，推理时按许可增删。

OLMo 家族另有独立成库的 OLMo 花园，讲后训练与奖励模型的完整流程；本库这 8 个目录聚焦各代技术报告本身。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [OLMo](olmo-1/olmo-1-analysis.md) | 第一次全栈公开（2024-02）：1B / 7B dense，7B 训 2.46T token，语料 Dolma |
| [OLMoE](olmoe/olmoe-analysis.md) | 1B-7B MoE 消融教材（2024-09）：64 选 8 dropless 路由，5T token，四种路由分析口径 |
| [OLMo 2](olmo-2/olmo-2-analysis.md) | 7B / 13B / 32B 三档（2025-01），训练总量最高 6.6T token，退火 + RLVR |
| [Olmo 3](olmo-3/olmo-3-analysis.md) | 118 页报告（2025-12），骨架继承 OLMo 2，QK-Norm、z-loss 等配置逐项可查 |
| [FlexOlmo](flexolmo/flexolmo-analysis.md) | 数据拥有者各自训练专家（2025-08，NeurIPS 2025），推理时按许可增删 |
| [Bolmo](bolmo/bolmo-analysis.md) | 字节级改造（2025-12）：从 Olmo 3 7B 出发，非因果边界预测 + 冻结主干蒸馏 |
| [Olmo Hybrid](olmo-hybrid/olmo-hybrid-analysis.md) | SWA 层整层换 Gated DeltaNet（2026-04），70 页报告 |
| [Olmo-core 3](olmo-core-3/olmo-core-3-analysis.md) | 训练系统报告（2026-10，168 页）：MoE 从 FSDP 换 DDP，吞吐几乎不随专家数下降 |
