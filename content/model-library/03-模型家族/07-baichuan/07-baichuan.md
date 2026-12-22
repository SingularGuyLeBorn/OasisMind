---
title: "07 · Baichuan"
category: "模型库"
tags: ["Baichuan", "家族导读"]
published: false
excerpt: "百川智能家族 8 个模型目录的导读与成员清单."
---
# Baichuan

百川智能在本库有 8 个目录，材料分成明显的两期。早期是 2023 年的开源底座：Baichuan-7B、13B 和 Baichuan 2，骨架跟随 LLaMA（decoder-only、pre-norm、SwiGLU、RoPE），公开材料多为 GitHub README 转写，能核对的是评测表、分词器对比和吞吐数字，训练配方写得很少。

后期百川把重心转向医学，M 线三代是本库收录的重点：M1 在 20T token 上从零训 14B 医学底座，自己设计注意力结构，对齐用 ELO、TDPO、PPO 三段；M2 换成 32B；M3 把底座做到 235B MoE，后训练拆成三段、教师从一个变多个。另有 Omni-1.5 做全模态：文本、图像、视频、音频进，文本和语音出，语音由模型端到端生成，不经过外挂 TTS。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [百川官网首页](baichuan/baichuan-analysis.md) | 医疗 C 端产品宣传抓取，看公司当前叙事用 |
| [Baichuan-7B](baichuan-7b/baichuan-7b-analysis.md) | 早期开源底座（2023），README 转写，含分词器对比与 PPL 外推曲线 |
| [Baichuan-13B](baichuan-13b/baichuan-13b-analysis.md) | 13B 档（2023），三张 5-shot 榜加量化前后分数表 |
| [Baichuan 2](baichuan-2/baichuan-2-analysis.md) | 2023 年秋天的中文开源基座（arXiv 2309.10305），骨架跟随 LLaMA |
| [Baichuan-M1-14B](m1-14b/m1-14b-analysis.md) | 医学线第一代（2025-02）：20T token 从零训 14B，自研注意力，三段对齐 |
| [Baichuan-M2-32B](m2-32b/m2-32b-analysis.md) | 医学线第二代（2025-09），底座升到 32B |
| [Baichuan-M3-235B](m3-235b/m3-235b-analysis.md) | 医学线第三代（2026-02）：235B MoE 底座，后训练三段、多教师 |
| [Baichuan-Omni-1.5](omni-1-5/omni-1-5-analysis.md) | 全模态模型（2025-01）：四模态输入，文本与端到端语音输出 |
