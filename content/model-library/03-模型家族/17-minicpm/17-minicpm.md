---
title: "17 · MiniCPM"
category: "模型库"
tags: ["MiniCPM", "家族导读"]
published: false
excerpt: "面壁智能 MiniCPM 家族 16 个模型目录的导读与成员清单."
---
# MiniCPM

MiniCPM（面壁智能 OpenBMB）的口号是「面壁小钢炮」，方向明确：端侧和小尺寸。本库收录 16 个目录，分四条线。

语言主线走端侧效率：MiniCPM3-4B（第三代）到 MiniCPM4（2025，0.5B 与 8B 两档稠密，报告 44 页，主结论是只用 Qwen3-8B 约 22% 的 token 追平其基准、128K 长文档端侧速度快 7 倍），再到 MiniCPM5 的 1B 与 2B。视觉线 MiniCPM-V 从 2.0（SigLip-400M 加 MiniCPM-2.4B，perceiver resampler 连接）一路到 4.5（arXiv 正式报告）；注意 `minicpm-v-4-6` 目录里装的其实是一篇完整论文 LLaVA-UHD v4。全模态线 MiniCPM-o 对标 GPT-4o 形态：o 2.6 是模型卡，o 4.5（2026-04）有 22 页报告，支持全双工。结构实验线有两个值得单独看的：MiniCPM-S 是 ProSparse 激活稀疏改造，MiniCPM-SALA（2026-02）把训好的稠密模型改成「四分之一稀疏注意力加四分之三线性注意力」的混合体，单卡跑 1M 上下文。

口径提醒：`minicpm4` 与 `minicpm4-1` 两个目录的源文经哈希比对完全相同，后者是 8B 上加混合推理的版本，共用同一份报告。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [MiniCPM 仓库页](minicpm/minicpm-analysis.md) | OpenBMB/MiniCPM 仓库抓取（有原文），当前发布 MiniCPM5-2B / 1B |
| [MiniCPM-V 2.0](minicpm-v-2/minicpm-v-2-analysis.md) | 视觉线起点（2024）：SigLip-400M + MiniCPM-2.4B |
| [MiniCPM-Llama3-V 2.5](minicpm-v-2-5/minicpm-v-2-5-analysis.md) | 换 Llama3 底座的视觉档（2024），模型卡 |
| [MiniCPM-V 2.6](minicpm-v-2-6/minicpm-v-2-6-analysis.md) | SigLip + Qwen2-7B（有原文），单图多图视频，8B 总参 |
| [MiniCPM-V 4.0](minicpm-v-4/minicpm-v-4-analysis.md) | SigLIP2 + MiniCPM4-3B，模型卡，评测表折叠未印 |
| [MiniCPM-V 4.5](minicpm-v-4-5/minicpm-v-4-5-analysis.md) | 视觉线正式报告（2025-09，25 页），高压缩率 2D-Resampler 谱系 |
| [MiniCPM-V 4.6](minicpm-v-4-6/minicpm-v-4-6-analysis.md) | 目录内实为 LLaVA-UHD v4 论文（2026-05，18 页） |
| [MiniCPM-o 2.6](minicpm-o-2-6/minicpm-o-2-6-analysis.md) | 全模态模型卡（2025，有原文），关联 MiniCPM-V 与 RLAIF-V 两篇论文 |
| [MiniCPM-o 4.5](minicpm-o-4-5/minicpm-o-4-5-analysis.md) | 全双工全模态报告（2026-04，22 页），9.34B 可学习参数 |
| [MiniCPM-S](minicpm-s/minicpm-s-analysis.md) | ProSparse 激活稀疏改造 1B，FATReLU 激活 |
| [MiniCPM-SALA](minicpm-sala/minicpm-sala-analysis.md) | 稠密改混合注意力（2026-02）：1/4 稀疏加 3/4 线性，单卡 1M 上下文 |
| [MiniCPM3-4B](minicpm3/minicpm3-analysis.md) | 第三代（有原文），32K 窗口加 LLMxMapReduce 长文说法 |
| [MiniCPM4](minicpm4/minicpm4-analysis.md) | 端侧报告（2025，44 页）：0.5B / 8B，22% token 追平 Qwen3-8B |
| [MiniCPM4.1](minicpm4-1/minicpm4-1-analysis.md) | 8B 上的混合推理版（有原文），源文与 MiniCPM4 字节相同 |
| [MiniCPM5-1B](minicpm5/minicpm5-analysis.md) | 1B 档（2026）：标准 LlamaForCausalLM，24 层，131K 上下文 |
| [MiniCPM5-2B](minicpm5-2b/minicpm5-2b-analysis.md) | 2B 档（2026），模型卡兼部署手册 |
