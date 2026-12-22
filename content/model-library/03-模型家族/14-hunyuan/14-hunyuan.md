---
title: "14 · Hunyuan"
category: "模型库"
tags: ["Hunyuan", "家族导读"]
published: false
excerpt: "腾讯混元家族 10 个模型目录的导读与成员清单."
---
# Hunyuan

腾讯混元在本库有 10 个目录，分语言模型和 3D 生成两条线。

语言线从 2024 年 11 月的 Hunyuan-Large 开始：389B 总参、52B 激活的 MoE，每层 1 个共享专家加 16 个专项专家，专家划分很粗。TurboS（2025-05）是业界第一个落地部署的大规模 Mamba 模型，Transformer、Mamba2、FFN 三类层混排，560B 总参、56B 激活。A13B（2025-06）是 13B 激活的紧凑档，报告只有 14 页。Hy3 把开源旗舰做到 295B，Hy4 preview（2026）拉到 770B，注意力从 GQA 换成 Gated DSA 加跨层索引复用，上下文到 1M，46 项评测全部高于上一代。

3D 线是三份生成报告：Hunyuan3D 1.0 用「多视图扩散加稀疏视图重建」两段式流程，2.0 把分辨率做上去，2.1 补 PBR 材质。三份报告都没有印绝对参数量，解析稿按流程讲数字。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [Hunyuan-Large](large/large-analysis.md) | 开源 MoE 起点（2024-11）：389B-A52B，共享加专项专家结构 |
| [Hunyuan-TurboS](turbos/turbos-analysis.md) | 首个大规模部署的 Mamba 混合模型（2025-05）：560B-A56B，256K 上下文 |
| [Hunyuan-A13B](a13b/a13b-analysis.md) | 紧凑档（2025-06）：13B 激活，14 页报告，后训练四步流程 |
| [Hy3](hy3/hy3-analysis.md) | 开源旗舰 295B（2026，有原文），HF 模型卡抓取 |
| [Hy4 preview](hy4-preview/hy4-preview-analysis.md) | 旗舰 770B（2026）：Gated DSA 加跨层索引复用，1M 上下文，46 项评测超前代 |
| [混元官网研究栏目](hunyuan/hunyuan-analysis.md) | 官网首页抓取，看研究卡片入口用 |
| [混元产品动态](pro/pro-analysis.md) | 腾讯云产品更新日志（有原文），按月倒排 |
| [Hunyuan3D 1.0](3d-1/3d-1-analysis.md) | 3D 生成起点（2024-11）：多视图扩散加稀疏视图重建两段式 |
| [Hunyuan3D 2.0](3d-2/3d-2-analysis.md) | 高分辨率扩散 3D（2025-01），28 页报告 |
| [Hunyuan3D 2.1](3d-2-1/3d-2-1-analysis.md) | 补 PBR 材质（2025-06）：DiT 出网格，Paint 上材质 |
