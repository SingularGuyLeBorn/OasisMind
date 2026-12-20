---
title: "LoopedTransformer · 循环深度与权重共享架构"
published: true
category: "LoopedTransformer"
tags: ["Looped Transformer", "Recurrent Depth", "权重共享", "潜在推理", "Universal Transformer"]
excerpt: "系统整理 Looped Transformer 的术语边界、数学机制、梯度传播与稳定性、代表论文同口径对照、推理 KV cache 折中，以及可运行的 PyTorch 最小实现。"
---
# LoopedTransformer · 循环深度与权重共享架构

标准 Transformer 每增加一层就新增一份独立权重，参数量与有效计算深度绑死。**Looped Transformer** 把两者拆开，只存放 $K$ 个物理块，让同一套参数沿深度方向反复执行 $R$ 轮，在不增加静态参数的前提下把有效深度拉长到 $N_{\mathrm{eff}} = l_{P} + KR + l_{C}$。

这一设计把模型能力拆成两个可独立检验的问题。第一，多步组合、算法迭代和长度外推到底需要多少独立参数，又需要多少计算深度。第二，在训练和推理时把同一组权重展开到十几甚至上百层后，残差尺度、梯度传播、逐 token 停机以及历史 KV cache 该如何协同。

![Looped Transformer 总体计算结构](images/looped-overview.png)

> 图 1: Looped Transformer 总体计算结构教学示意，对比折叠权重布局与展开 $R=4$ 轮后的实际前向计算图。

- 图 1 解析 1: 折叠视角显示模型仅保存 Prelude ($l_{P}$ 层)、循环核 Core ($K$ 个物理块，权重 $\theta_{\mathrm{core}}$) 与 Coda ($l_{C}$ 层)，绿色虚线表示可选的输入潜态重注入 $e$。
- 图 1 解析 2: 展开视角下第 1 轮到第 4 轮复用完全相同的权重张量，前向计算图随 $R$ 线性变深，但参数文件大小保持恒定。
- 图 1 解析 3: 这是教学示意结构，不同论文对是否保留独立 Prelude/Coda 以及是否每轮重注入输入有各自变体。

## 1. 知识库结构与真实依赖

| 章节 | 核心技术对象 | 回答的问题 | 前置依赖 |
| --- | --- | --- | --- |
| [1 概念边界与演进](1-概念边界与演进/1-概念边界与演进.md) | Looped、Recurrent-depth、Weight-tied、Universal、Recursive 术语与 2016–2026 关键节点 | 不同论文说「循环」时是否真指同一结构，概念前身与工程原型如何衔接 | 标准 Transformer 层结构 |
| [2 数学机制与训练动态](2-数学机制与训练动态/2-数学机制与训练动态.md) | $(K \otimes R)$ 展开方程、ACT/退出门/MoR 路由、Full BPTT、Truncated BPTT 与 DEQ 不动点 | 参数与 FLOPs 为何分离，反向梯度如何累加，何时存在收敛或发散边界 | 第 1 章记号与矩阵微积分 |
| [3 代表工作系统与验证](3-代表工作系统与验证/3-代表工作系统与验证.md) | UT、ALBERT、Giannou、Saunshi、Huginn、MoR、Ouro、Fully Looped、DeepLoop，KV cache 与 PyTorch 最小实验 | 各代表工作在同口径维度上有何差异，推理早停如何处理 KV 缺失，如何验证权重复用 | 第 2 章方程与反向传播 |

## 2. 按任务进入的阅读入口

需要辨析论文术语或追查原始年份时，直接进入 [1.1.1 术语边界与结构分类](1-概念边界与演进/1.1-术语与历史脉络/1.1.1-术语边界与结构分类.md) 与 [1.1.2 历史演进与关键节点](1-概念边界与演进/1.1-术语与历史脉络/1.1.2-历史演进与关键节点.md)。

准备推导训练显存、学习率稳定性或退出门正则时，从 [2.1.1 共享块展开与参数算力分离](2-数学机制与训练动态/2.1-核心方程与停止机制/2.1.1-共享块展开与参数算力分离.md) 顺读到 [2.2.1 循环展开梯度与不动点边界](2-数学机制与训练动态/2.2-反向传播与稳定性/2.2.1-循环展开梯度与不动点边界.md)。

评估部署延迟、KV cache 复用或横向对比 MoE / SSM / CoT 时，进入 [3.1.1 代表工作同口径对照](3-代表工作系统与验证/3.1-代表论文与相邻路线/3.1.1-代表工作同口径对照.md) 与 [3.2.1 推理 KV 缓存与系统折中](3-代表工作系统与验证/3.2-推理系统与开放问题/3.2.1-推理KV缓存与系统折中.md)。想用最小代码核对参数共享和梯度流，直接运行 [3.3.1 PyTorch 最小循环 Transformer 实验](3-代表工作系统与验证/3.3-最小可运行实现/3.3.1-PyTorch最小循环Transformer实验.md) 对应的脚本。

## 3. 与现有指南库的分工

本库专注于 Looped / Recurrent-depth 架构的完整推导、多篇同口径对照、原创机制图示与最小可运行验证。若需查看该方向在通用 LLM 架构总图中的位置，可交叉查阅 [LLMGuide 2.8.4 循环 Transformer](../LLMGuide/2-核心原理与架构/2.8-其他架构方向/2.8.4-循环Transformer/2.8.4-循环Transformer.md) 与 [LargeLanguageModelGuide 2.8.4 循环 Transformer](../LargeLanguageModelGuide/2-核心原理与架构/2.8-其他架构方向/2.8.4-循环Transformer/2.8.4-循环Transformer.md)。
