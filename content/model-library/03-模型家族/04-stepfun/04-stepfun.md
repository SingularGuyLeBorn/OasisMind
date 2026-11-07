---
title: "04 · StepFun"
category: "模型库"
tags: ["StepFun", "家族导读"]
published: false
excerpt: "StepFun 阶跃星辰家族 8 个模型目录的导读与成员清单."
---
# StepFun

StepFun（阶跃星辰）在本库有 8 个目录。这个家族的公开材料分两层：早期是微信通稿和平台页，讲公司叙事和产品卡；从 Step-3 起才有带完整技术细节的报告，而且目标函数很鲜明——模型和系统一起设计，把每百万 token 的 decode 成本当一等公民。

Step-3 是这条线的基准点：321B 的模型围绕「一张卡每秒能吐多少 token」做算术，MFA 注意力的算术强度、MoE 稀疏度下限、AFD 三级流水都由此推出。Step 3.5 Flash 延续同一思路做到 67 页报告；Step3-VL-10B 则把之前一直挂在语言模型上的视觉部分单独成篇。2026 年的 Step 5 Preview 把旗舰拉到 600B 总参、27B 激活、1M 上下文，主攻长程编程、Agent 与金融分析，但只有发布页，没有技术报告。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [Step-1 见面长文](step1/step1-analysis.md) | 公司公开露面（2024-03）：Scaling Laws 口号与 Step-1 / 1V / 2 预览三件套 |
| [Step-2 发布通稿](step2/step2-analysis.md) | WAIC 2024 通稿：Step-2 万亿 MoE 正式版、Step-1.5V、Step-1X DiT |
| [Step-3](step3/step3-analysis.md) | 模型-系统协同设计报告（2025-07）：MFA 注意力 + AFD，围绕 decode 成本设计 |
| [Step 3.5 Flash](step3-5-flash/step3-5-flash-analysis.md) | 延续 Step-3 思路的 67 页报告（2026-02），成本导向的完整技术披露 |
| [Step 3.7 Flash](step3-7-flash/step3-7-flash-analysis.md) | 产品页通告：Agent / Coding / 多模态涨分汇报，无架构细节 |
| [Step3-VL-10B](step3-vl-10b/step3-vl-10b-analysis.md) | 10B 视觉语言模型独立报告（2026-01），50 页完整技术披露 |
| [Step 5 Preview](step5-preview/step5-preview-analysis.md) | 旗舰 600B-A27B（2026-09），1M 上下文，主攻长程编程与 Agent，仅发布页 |
| [StepFun 开放平台](stepfun/stepfun-analysis.md) | 文档中心落地页抓取，看产品矩阵入口用 |
