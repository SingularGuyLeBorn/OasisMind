---
title: "16 · Llama"
category: "模型库"
tags: ["Llama", "家族导读"]
published: false
excerpt: "Meta Llama 家族 7 个模型目录的导读与成员清单."
---
# Llama

Llama（Meta）是开放权重浪潮的起点家族，本库收录 7 个目录。材料最厚的是两份正式报告：Llama 2（2023-07）正文 36 页加 30 多页附录，预训练基座与 Chat 对齐两条线并行，其中 34B 只在论文里报告、没有发布；「The Llama 3 Herd of Models」（2024-07）92 页，标题里的 herd 指一群模型——8B、70B、405B 三档各有预训练版和指令版，外加 Llama Guard 3 和多模态实验。读它要先注意：全文分数都是 3.1 这批的，统称 Llama 3 只是为了简洁。

Llama 3.2 和 Llama 4 只有官方博客：3.2 主攻边缘侧小模型和视觉（2024-09），4 代进入原生多模态 MoE（2025-04），正文都是评测表加做法概述。Llama 3.3 只有一张 5 页的官方模型卡。另有一个口径发现：`llama3` 与 `llama3-1` 两个目录的源文字节级相同（SHA256 一致），解析稿做了逐文件哈希比对确认。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [llama-models 仓库](llama/llama-analysis.md) | Meta 官方仓库 README 抓取，下载与推理入口 |
| [Llama 2](llama2/llama2-analysis.md) | 第二代开放权重（2023-07）：7B 到 70B，Chat 对齐线完整披露 |
| [Llama 3 Herd](llama3/llama3-analysis.md) | 92 页报告（2024-07）：三档语言模型加安全与多模态实验 |
| [Llama 3.1](llama3-1/llama3-1-analysis.md) | 与 llama3 目录源文字节相同（有原文），哈希比对见解析稿 |
| [Llama 3.2](llama3-2/llama3-2-analysis.md) | 边缘侧与视觉（2024-09）：1B / 3B 小模型加 11B / 90B 视觉档 |
| [Llama 3.3](llama3-3/llama3-3-analysis.md) | 5 页官方模型卡，无方法章节 |
| [Llama 4](llama4/llama4-analysis.md) | 原生多模态 MoE 发布博客（2025-04）：Scout / Maverick / Behemoth 预览 |
