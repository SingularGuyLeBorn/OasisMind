---
title: "18 · MiniMax"
category: "模型库"
tags: ["MiniMax", "家族导读"]
published: false
excerpt: "MiniMax 家族 9 个模型目录的导读与成员清单."
---
# MiniMax

MiniMax 在本库有 9 个目录。这条线公开材料里最值得读的是两份完整报告：MiniMax-01（2025-01，68 页）把 lightning attention 与 softmax 注意力按 7:1 循环排列的混合结构讲透了，注意力部分有一条从 TransNormer 出发的清晰家谱；M1（2025-06）在 456B 总参、45.9B 激活的骨架上做长推理 RL。更早的 abab6.5（2024-04）只有一页发布稿，「trillion 参数」是它留下的少数硬数字。

M2 系列（2026）换了一种材料形态：M2 的报告讲的是一个系列而不是单个模型——架构和预训练数字属于旗舰 M2，数据管线与 Forge 被描述成从 M2 到 M2.5、M2.7 一路演进的组件，主评测几乎全押在 M2.7 上，解析稿专门提醒要把「M2 的架构数」和「M2.7 的分数」分开记。M2.1、M2.5、M2.7、M3 各自只有模型卡：M2.7 页面只印了 229B 一个规模数，M3 的结构信息只有一句规格加 MoE、MSA 两个名字。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [abab6.5 发布页](abab/abab-analysis.md) | 一页发布稿（2024-04，有原文）：trillion 参数，200K 上下文 |
| [MiniMax-01](minimax-01/minimax-01-analysis.md) | 68 页报告（2025-01）：lightning 与 softmax 注意力 7:1 混合，加 VL-01 |
| [MiniMax-M1](minimax-m1/minimax-m1-analysis.md) | 456B-A45.9B（2025-06）：32 专家，长推理 RL |
| [MiniMax-M2](minimax-m2/minimax-m2-analysis.md) | 系列报告（2026，35 页）：架构属 M2，评测押 M2.7 |
| [MiniMax-M2.1](minimax-m2-1/minimax-m2-1-analysis.md) | 模型卡：五张评测表加部署参数 |
| [MiniMax-M2.5](minimax-m2-5/minimax-m2-5-analysis.md) | 模型卡内嵌发布博客：编程、搜索、办公、RL Scaling |
| [MiniMax-M2.7](minimax-m2-7/minimax-m2-7-analysis.md) | 模型卡：229B，fp8 标签，四张柱状图 |
| [MiniMax-M3](minimax-m3/minimax-m3-analysis.md) | 模型卡：MoE 与 MSA 两个名字，七张榜单成绩 |
| [MiniMax-AI 组织页](minimax/minimax-analysis.md) | GitHub 组织主页抓取，置顶仓库是 M2.7 |
