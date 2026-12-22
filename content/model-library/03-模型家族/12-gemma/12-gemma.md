---
title: "12 · Gemma"
category: "模型库"
tags: ["Gemma", "家族导读"]
published: false
excerpt: "Google Gemma 家族 6 个模型目录的导读与成员清单."
---
# Gemma

Gemma 是 Google DeepMind 的开放权重线，与 Gemini 共享研究和技术，定位是「实用尺寸的开放模型」。本库收录 6 个目录：四代技术报告加一张版本年表。

四代报告的体量都在 20 页上下，正文约 10 页，写法规矩：Gemma 1（2024-02）随 Gemini 研究放出 2B、7B；Gemma 2（2024-06）给 2B、9B、27B 三档，标题直说「实用尺寸」；Gemma 3（2025-03）扩到 1B、4B、12B、27B 并加视觉；Gemma 3n 是面向端侧的型号，模型卡只有规格和基准，结构信息很少；Gemma 4（2026-06）原生多模态，五个尺寸里第一次出现 MoE 档（26B-A4B），上下文到 256K。版本年表页把 2024 年 2 月到 2026 年 6 月的 36 条发布记录排在一张表里，适合查某个具体尺寸是什么时候放出的。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [Gemma 版本年表](gemma/gemma-analysis.md) | 官方版本页（2024-02 至 2026-06），36 条记录查发布日期用 |
| [Gemma 1](gemma-1/gemma-1-analysis.md) | 初代报告（2024-02）：2B / 7B，基于 Gemini 研究 |
| [Gemma 2](gemma-2/gemma-2-analysis.md) | 实用尺寸改进（2024-06）：2B / 9B / 27B 三档 |
| [Gemma 3](gemma-3/gemma-3-analysis.md) | 第三代（2025-03）：1B 到 27B 四档，加视觉 |
| [Gemma 3n](gemma-3n/gemma-3n-analysis.md) | 端侧型号模型卡（2025-06 更新），规格与基准，结构从略 |
| [Gemma 4](gemma-4/gemma-4-analysis.md) | 第四代（2026-06）：原生多模态五档，首次加入 MoE 26B-A4B，256K 上下文 |
