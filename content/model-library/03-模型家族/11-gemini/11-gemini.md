---
title: "11 · Gemini"
category: "模型库"
tags: ["Gemini", "家族导读"]
published: false
excerpt: "Google Gemini 家族 17 个模型目录的导读与成员清单."
---
# Gemini

Gemini（Google DeepMind）在本库有 17 个目录。材料的厚度沿时间明显递减：Gemini 1.0 是 90 页的完整报告（主体是评测，模型部分只有一页多）；1.5 讲百万 token 上下文；2.0 只剩发布博客；进入 3.x 之后，主线材料变成模型卡，而且每张小卡大量章节只写一句「见上一代的卡」——架构、训练数据、硬件都层层上转，3.8 Flash 有十处指向 3.7 Flash 的卡。读 3.x 系列时，解析稿会标清每张卡上真正属于这个型号的内容只有哪几块（通常是规格、一张成绩表、一张安全增量表），其余章节要回溯到 Gemini 3 Pro 的卡。

主线之外有三个专项目录：Gemini Diffusion 是实验性文本扩散模型的介绍页；Gemini Robotics 一份报告里装着两个模型（直接控制机器人的 VLA 和做具身推理的 Robotics-ER），读时最容易混的是名字与检查点的关系；Project Astra 是产品介绍页，讲 Gemini 的助手形态。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [Gemini 模型页](gemini/gemini-analysis.md) | DeepMind 官网模型页抓取，主角是 3.8 Flash，无技术正文 |
| [Gemini 1.0](gemini-1/gemini-1-analysis.md) | 90 页报告（2023-12），主体是评测，原生多模态起点 |
| [Gemini 1.5](gemini-1-5/gemini-1-5-analysis.md) | 百万 token 上下文（2024-02 起多次更新），Pro 与 Flash 四型号并列 |
| [Gemini 2.0](gemini-2/gemini-2-analysis.md) | 「Agentic 时代」发布博客（2024-12），一张 13 行评测表 |
| [Gemini 2.5](gemini-2-5/gemini-2-5-analysis.md) | 2.X 家族卡：2.5 Pro / Flash 加上 2.0 两档，一张六列对照表 |
| [Gemini 2.5 Flash-Lite](gemini-2-5-flash-lite/gemini-2-5-flash-lite-analysis.md) | 正式开放公告（2025-07），三列对比表加价格 |
| [Gemini 3 Pro](gemini-3/gemini-3-analysis.md) | 3 代主卡（2025-11 发布，2026-05 更新），后续小卡的章节都上转到它 |
| [Gemini 3 Flash](gemini-3-flash/gemini-3-flash-analysis.md) | 3 代 Flash 卡：自有内容五块，成绩表是图片 |
| [Gemini 3.1 Pro](gemini-3-1-pro/gemini-3-1-pro-analysis.md) | 7 页模型卡（2026-02）：1M 上下文，64K 输出，16 基准 20 行表 |
| [Gemini 3.1 Flash-Lite](gemini-3-flash-lite/gemini-3-flash-lite-analysis.md) | 高并发低延迟档（2026-05 更新），定位翻译与分类 |
| [Gemini 3.5 Flash](gemini-3-5-flash/gemini-3-5-flash-analysis.md) | 模型卡（2026-05）：自有内容四块，其余指向 3 Flash |
| [Gemini 3.6 Flash](gemini-3-6-flash/gemini-3-6-flash-analysis.md) | 模型卡（2026-07）：九处「见 3.5 Flash 的卡」 |
| [Gemini 3.7 Flash](gemini-3-7-flash/gemini-3-7-flash-analysis.md) | 模型卡（2026-08）：22 行成绩表是主要增量 |
| [Gemini 3.8 Flash](gemini-3-8-flash/gemini-3-8-flash-analysis.md) | 模型卡（2026-09）：十处上转 3.7 Flash，16 行成绩表 |
| [Gemini Diffusion](gemini-diffusion/gemini-diffusion-analysis.md) | 实验性文本扩散模型介绍页，十行基准加两行速度 |
| [Gemini Robotics](gemini-robotics/gemini-robotics-analysis.md) | 一份报告两个模型：VLA 控制 + Robotics-ER 具身推理 |
| [Project Astra](project-astra/project-astra-analysis.md) | 助手形态介绍页，17 页，无模型名与指标 |
