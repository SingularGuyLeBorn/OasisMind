---
title: "20 · OpenAI"
category: "模型库"
tags: ["OpenAI", "家族导读"]
published: false
excerpt: "OpenAI 家族 22 个模型目录的导读与成员清单."
---
# OpenAI

OpenAI 在本库有 22 个目录，材料厚度呈一个倒 U 形。早期是论文时代：GPT-1 到 GPT-3、InstructGPT 都是完整论文，GPT-3 有 75 页，把「预训练加少样本提示」这条路线立了起来；InstructGPT 的 68 页是 RLHF 的奠基文献。GPT-4 技术报告（2023-03）开始划边界：只讲评测与安全，不讲架构、数据和训练。之后的系统卡（GPT-4.5、o 系列、GPT-5、GPT-5.5、Operator）主体都是评测，模型描述通常不到两页。产品公告（GPT-4.1、GPT-5.1、5.2、5.4、5.6、GPT-6 Astra）则以「能力项」为叙述单位，每项配一两个基准加客户案例，架构信息为零。

o 系列值得单独读：o1 系统卡确立了「推理时把 CoT 拉长就是 TestingTime 上多花算力」的框架；o3-mini、o3 / o4-mini 的卡把「讲模型本身」的篇幅压到一页半，能确认的只剩三件事——在 CoT 上做大规模 RL、工具调用发生在 CoT 内部、安全上用 deliberative alignment。gpt-oss（2025-08）是多年后第一次放出开放权重（120b 与 20b），模型卡反而比同期系统卡肯写结构。Codex 相关的 GPT-5.3-Codex 公告主语是产品，模型只是 Codex 变强的原因。

## 成员清单

| 模型 | 一句话 |
|---|---|
| [GPT-1](gpt-1/gpt-1-analysis.md) | 起点（2018）：预训练加任务微调的迁移框架 |
| [GPT-2](gpt-2/gpt-2-analysis.md) | 无监督多任务（2019）：质疑「单任务单领域」范式 |
| [GPT-3](gpt-3/gpt-3-analysis.md) | 75 页（2020）：确立 few-shot 路线，架构表与数据配比齐全 |
| [InstructGPT](instructgpt/instructgpt-analysis.md) | RLHF 奠基（2022，68 页）：从「预测下一个 token」到「听从指令」 |
| [ChatGPT 公告](chatgpt-gpt-3-5/chatgpt-gpt-3-5-analysis.md) | 2022 年公告：基座、兄弟、前代三种关系写清谱系 |
| [GPT-4 技术报告](gpt-4-series/gpt-4-series-analysis.md) | 划边界的一代（2023-03，100 页含系统卡）：只讲评测与安全 |
| [GPT-4.1](gpt-4-1/gpt-4-1-analysis.md) | API 发布公告（2025）：能力项叙事，无架构信息 |
| [GPT-4.5](gpt-4-5/gpt-4-5-analysis.md) | 系统卡（2025-02）：模型描述不到两页，其余是评测 |
| [o1 系统卡](o-series/o-series-analysis.md) | 推理时扩展框架（2024-12，有原文）：CoT 拉长 = TestingTime 算力 |
| [o3-mini](o3-mini/o3-mini-analysis.md) | 系统卡（2025-01）：模型信息三类，三十多页评测 |
| [o3 / o4-mini](o3-o4-mini/o3-o4-mini-analysis.md) | 系统卡（2025-04）：CoT 内工具调用，deliberative alignment |
| [gpt-oss](gpt-oss/gpt-oss-analysis.md) | 开放权重回归（2025-08）：120b 与 20b，结构肯写了 |
| [Operator 系统卡](operator-computer-use/operator-computer-use-analysis.md) | computer use 产品的安全卡（2025-01），注入与监控评测 |
| [GPT-5 系统卡](gpt-5-series/gpt-5-series-analysis.md) | 60 页（2025-08）：产品安全、红队、Preparedness 三块 |
| [GPT-5.1](gpt-5-1/gpt-5-1-analysis.md) | 产品公告（2025-11）：语气与听话程度，无评测分数 |
| [GPT-5.2](gpt-5-2/gpt-5-2-analysis.md) | 产品公告（2025-12）：经济价值任务与编程 |
| [GPT-5.3-Codex](gpt-5-3-codex/gpt-5-3-codex-analysis.md) | Codex 产品公告（2026-02），主语是产品 |
| [GPT-5.4](gpt-5-4/gpt-5-4-analysis.md) | 产品公告（2026-03）：完整评测总表加 API 价格表 |
| [GPT-5.5](gpt-5-5/gpt-5-5-analysis.md) | 产品公告（2026-04）：唯一架构信息是「为 GB200 / GB300 协同设计」 |
| [GPT-5.6](gpt-5-6/gpt-5-6-analysis.md) | 产品发布页（2026-07）：七块能力项加五页评测总表 |
| [GPT-6 Astra](gpt-6/gpt-6-analysis.md) | 新一代发布页：Astra / Sol / Luna 三档，脚注 17 条 |
| [OpenAI Models 页](openai/openai-analysis.md) | 开发者站选型入口，当前挂 GPT-6 三档 |
