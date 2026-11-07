---
title: "08 · Claude"
category: "模型库"
tags: ["Claude", "家族导读"]
published: false
excerpt: "Anthropic Claude 家族 32 个模型目录的导读与成员清单."
---
# Claude

Claude（Anthropic）是本库收录最多的家族，32 个目录从 2023 年 3 月的初代公告排到 2026 年 9 月的 Opus 5.5。这个家族没有公开过架构报告，材料分两类：早期是产品公告（只有评测表和价格，没有训练细节）；从 Claude 3.7 Sonnet 起，主线材料换成系统卡（System Card），内容按风险类型组织——常规防护、agentic 安全、对齐评估、reward hacking、RSP 评测，收口在部署决策（ASL-2 / ASL-3）上。

读系统卡要抓住一条暗线：Anthropic 的 Responsible Scaling Policy。每张卡的核心问题是「这个模型按哪一档防护标准上线」，能力评测只是证据的一部分。Opus 4.5 起稳定在 ASL-3；2026 年的 Fable / Mythos 线引入了另一种组织方式——同一个模型按防护松紧分成两种配置，Fable 面向一般使用，Mythos 只给审核过的机构。Sonnet 5 的卡则把话说得很白：「最强的 Sonnet，但不推进能力前沿」，整张卡的写法都由这句定位决定。

各代之间有大量共用文件：Opus 4 与 Sonnet 4 是同一份 123 页系统卡，Fable 5 与 Mythos 5 字节相同，解析稿会注明本篇侧重哪一档。目录里标「有原文」的表示另有 MinerU 转写的英文原稿可查。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [Claude 模型概览页](claude/claude-analysis.md) | 平台文档「Models overview」抓取，当前型号选型入口 |
| [Claude 1](claude-1/claude-1-analysis.md) | 初代公告（2023-03），结束封闭 alpha，介绍 Claude 与 Claude Instant |
| [Claude Instant 1.2](claude-instant-1-2/claude-instant-1-2-analysis.md) | 轻量档更新（2023-08），一张七行基准表 |
| [Claude 2](claude-2/claude-2-analysis.md) | 第二代公告（2023-07），给出上下文长度与几组评测分数 |
| [Claude 2.1](claude-2-1/claude-2-1-analysis.md) | 200K 上下文（2023-11），幻觉率下降，API 工具使用 |
| [Claude 3 家族公告](claude-3/claude-3-analysis.md) | Opus / Sonnet / Haiku 三档确立（2024-03），引入视觉 |
| [Claude 3 Opus](claude-3-opus/claude-3-opus-analysis.md) | 42 页模型卡的 Opus 视角：新顶档从哪来 |
| [Claude 3 Sonnet](claude-3-sonnet/claude-3-sonnet-analysis.md) | 同一份卡的 Sonnet 视角：Claude 2 继任者的位置 |
| [Claude 3 Haiku](claude-3-haiku/claude-3-haiku-analysis.md) | 最快档公告（2024-03），一张十二行对比表 |
| [Claude 3.5 Sonnet](claude-3-5-sonnet/claude-3-5-sonnet-analysis.md) | 中档反超（2024-06），同期介绍 Artifacts |
| [Claude 3.5 Haiku](claude-3-5-haiku/claude-3-5-haiku-analysis.md) | 3.5 代小档（2024-10），与 computer use 同场发布 |
| [computer use 公告](claude-computer-use/claude-computer-use-analysis.md) | 同一场公告的 computer use 视角（2024-10），公开 beta |
| [Claude 3.7 Sonnet](claude-3-7-sonnet/claude-3-7-sonnet-analysis.md) | 首份系统卡（43 页，有原文）：混合推理模型，主角是安全评测而非能力榜 |
| [Claude 4 公告](claude-4/claude-4-analysis.md) | Opus 4 与 Sonnet 4 发布（2025-05），产品博客形式 |
| [Claude Opus 4](claude-opus-4/claude-opus-4-analysis.md) | 123 页系统卡的 Opus 视角：ASL-3 与对齐审计 |
| [Claude Sonnet 4](claude-sonnet-4/claude-sonnet-4-analysis.md) | 同一份卡的 Sonnet 视角：为什么留在 ASL-2 |
| [Claude Opus 4.1](claude-opus-4-1/claude-opus-4-1-analysis.md) | 系统卡增补（2025-08）：逐项论证「风险画像没有变」 |
| [Claude Sonnet 4.5](claude-sonnet-4-5/claude-sonnet-4-5-analysis.md) | 149 页系统卡（2025-09，有原文）：核心问题是 ASL-3 还是 ASL-4 |
| [Claude Haiku 4.5](claude-haiku-4-5/claude-haiku-4-5-analysis.md) | 小而快的混合推理档（2025-10），对照物是 Opus 4.1 与 Sonnet 4.5 |
| [Claude Opus 4.5](claude-opus-4-5/claude-opus-4-5-analysis.md) | 按 ASL-3 部署（2025-11，有原文），AI R&D-4 阈值论证 |
| [Claude Opus 4.6](claude-opus-4-6/claude-opus-4-6-analysis.md) | 能力全面提升（2026-02），隐藏破坏与过度 agent 化两项指标上升但未改部署结论 |
| [Claude Sonnet 4.6](claude-sonnet-4-6/claude-sonnet-4-6-analysis.md) | Sonnet 实质提升（2026-02，有原文），若干评测接近 Opus 4.6 |
| [Claude Mythos Preview](claude-mythos-preview/claude-mythos-preview-analysis.md) | 前沿跳步（2026-04，有原文）：不一般发布，只进防御性网络安全计划 |
| [Claude Opus 4.7](claude-opus-4-7/claude-opus-4-7-analysis.md) | 232 页系统卡（2026-04，有原文），模型被写成只输出文本 |
| [Claude Opus 4.8](claude-opus-4-8/claude-opus-4-8-analysis.md) | 一般访问最强档（2026-05，有原文），对照组换成 Mythos Preview |
| [Claude Fable 5](claude-fable-5/claude-fable-5-analysis.md) | Fable / Mythos 双配置的一般访问档（2026-06，有原文），高风险领域额外防护 |
| [Claude Mythos 5](claude-mythos-5/claude-mythos-5-analysis.md) | 同一模型的低防护配置，只给受审核伙伴 |
| [Claude Sonnet 5](claude-sonnet-5/claude-sonnet-5-analysis.md) | 「最强 Sonnet 但不推进前沿」（2026-06，有原文），145 页 |
| [Claude Opus 5](claude-opus-5/claude-opus-5-analysis.md) | Opus 档换代（2026-07，有原文），智能体编码与长程知识工作增益最大 |
| [Claude Fable 5.1](claude-fable-5-1/claude-fable-5-1-analysis.md) | 双配置第二代（2026-09，有原文），同档能力接入 Claude Security |
| [Claude Mythos 5.1](claude-mythos-5-1/claude-mythos-5-1-analysis.md) | 5.1 的低防护档，直接访问仍只给审核过的机构 |
| [Claude Opus 5.5](claude-opus-5-5/claude-opus-5-5-analysis.md) | 最新 Opus 系统卡（2026-09，有原文），230 页，知识截止 2026-06 |
