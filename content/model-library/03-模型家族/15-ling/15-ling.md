---
title: "15 · Ling / Ring"
category: "模型库"
tags: ["Ling", "家族导读"]
published: false
excerpt: "蚂蚁百灵 Ling / Ring 家族 8 个模型目录的导读与成员清单."
---
# Ling / Ring

Ling 是蚂蚁集团的开源模型线（GitHub 组织 inclusionAI），本库收录 8 个目录。这条线的叙事一直围着「激活效率」转：Ling-Lite 的论文标题就是 Every FLOP Counts，在没有顶级 GPU 的条件下把 300B MoE 训出来；Ling 2.0 把通用推理底座推到 1T 规模；Ring-1T 建在 Ling-1T-base 上接着训，是 1T 总参、约 50B 激活的推理型号。

读这条线要留心两个口径问题。一是 Ling 与 Ring 的分工：Ling 是底座，Ring 是其上的推理型号，Ring-2.6-1T 写作 1T-A63B，和 Ring-1T 的 50B 激活不是同一个数，不能混记。二是 Ling 3.0 flash 的模型卡里 127B（侧栏）、124B（总参）、5.1B（激活）三个数并存，卡上没有解释那 3B 差值，解析稿对此做了专门说明。Ling and Ring 2.6 的 43 页报告把两条线合并交代。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [inclusionAI 组织页](ling/ling-analysis.md) | GitHub 组织抓取（有原文），蚂蚁开源版图入口 |
| [Ling-Lite](ling-lite/ling-lite-analysis.md) | Every FLOP Counts（2025-03）：无高端 GPU 训 300B MoE |
| [Ling-plus](ling-plus/ling-plus-analysis.md) | Ling-plus 模型卡抓取，下载表与 Quickstart |
| [Ling 2.0](ling-2-0/ling-2-0-analysis.md) | 通用推理底座上 1T（2025-10），副标题 Every Activation Boosted |
| [Ring-1T](ring-1t/ring-1t-analysis.md) | 1T-A50B 推理型号（2025-10，有原文），建在 Ling-1T-base 上 |
| [Ling 2.5-1T](ling-2-5/ling-2-5-analysis.md) | HF 模型卡（12 页）：发布说明、评测表、吞吐与长上下文图 |
| [Ling / Ring 2.6](ling-2-6/ling-2-6-analysis.md) | 两线合并的 43 页技术报告（2026-06） |
| [Ling 3.0 flash](ling-3-0/ling-3-0-analysis.md) | 124B-A5.1B（有原文）：激活约为 Ring-2.6-1T 的 8.1%，口径解析见本稿 |
