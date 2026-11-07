# Open-MOPD 项目页中译

> 原文：https://bytedtsinghua-sia.github.io/Open-MOPD/
> 中文全译，表格数字保持原文。

**Open-MOPD：诊断并修复多教师在线策略蒸馏中的能力不均衡。** 我们推出了第一个完全开源的多教师在线蒸馏配方。Open-MOPD 在同一个共享学生上把融合缺口从 3.50 分降到 0.31 分。

作者：Shiyuan Feng, Hanlin Wu, Zheng Jiang, Bingxiang He, Wei-Ying Ma, Ya-Qin Zhang, Hao Zhou（清华 AIR 与字节 Seed 等）。

## 第一个完全开源的 MOPD 配方

Open-MOPD 给出了从公开基座模型到统一学生的完整路径：混合领域 SFT、三个独立训练的领域 RL 教师、硬路由的多教师在线蒸馏，以及配套的数据集、训练设置、检查点和评测套件。

配方平衡两个约束：模型容量必须足以闭合长推理轨迹（否则截断会混淆诊断）；实验可行性又要足够低成本，以便重复完整流程和机制消融。SmolLM3-3B-Base 是「能力不足的 1.7B」与「够强但贵得多的 7B」之间的折中点。

### 训练配方

- **基座模型**：SmolLM3-3B-Base（完全开放，3B，64K 上下文）
- **阶段 I · MixSFT**：数学 OpenR1-Math-93k；代码 OCR-50k；IF Instruction-Nemotron
- **阶段 II · 教师**：RL-Math 用 DAPO-Math-17k；RL-Code 用 DeepScaler-24k；RL-IF 用 Nemotron-IF-RL-46k
- **阶段 III · Open-MOPD**：token 份额均衡 + 缺口跟随分配 + 奖励刷新 → 一个统一学生

## 朴素 MOPD 的初步结果

融合缺口：数学 1.89、代码 2.45、IF 6.16 分。数学、代码和指令遵循专家都能通过 RL 获得能力，但当三个教师更新同一个共享学生时，这些能力并不会简单相加。即使用已知领域标签做正确的硬路由，朴素 M-OPD 仍低于逐领域的 RouteOPD 参照，短 IF 回答上的缺口最大。

## 诊断问题

论文先检验路由教师分歧，再测量优化预算失衡的两个来源：回答 token 份额与陈旧奖励下移动的师生差距。

**教师分歧可测量，但不是瓶颈。** 对每个生成的 token，教师分歧是教师给它赋的最高与最低 log 概率之差。平均分歧 0.126 nat；只有 0.62% 的 token 超过 1 nat（IF 上为 3.9%）。屏蔽高分岐 token 或用教师共识替换其信号，总分反而下降 0.52 到 0.83 分。

**prompt 份额不等于 token 份额。** prompt 份额为 39.8/39.8/20.3%；梯度 token 份额为 49.7/49.3/0.99%（数学/代码/IF）。数学与代码回答约 10,500 token，IF 约 409 token。IF 需要约 33.6 倍过采样才能拿到三分之一 token 预算。prompt 频率并不决定各领域在梯度 token 中的份额。

**移动的师生差距让预算漂移。** 一个领域的训练预算 ≈ 回答 token 数 × 每 token 平均绝对奖励。由于各领域差距闭合速度不同，IF 的份额在 25 步内从 48.7% 跌到约 9%，代码从 39.6% 升到 63.8%。即使做了 token 份额均衡，有效预算仍会随领域差距缩小而漂移。

**重复内层更新让奖励陈旧。** 把三个领域合进一个学生需要足够大的混合 rollout batch 来估计和平衡预算；这个大 batch 被切成多个 PPO minibatch 更新。轨迹采样时是 on-policy 的，但每次更新后学生就变了，而冻结教师不变；于是用 rollout 时学生概率计算的稠密奖励就与当前策略不一致。rollout 到当前的 KL 在 K=4 时达 0.059，K=32 时达 0.216；被 clip 的 token 比例达 0.86。

## 方法：Open-MOPD

Open-MOPD 保留硬教师路由与 on-policy 蒸馏目标，但显式控制每个领域获得多少更新预算，并在每次内层更新前刷新依赖学生的奖励。教师给学生访问的状态打分，不生成示范。

记号：$s_d$ 是当前 batch 中领域 $d$ 的回答 token 份额；$m_d$ 是该领域逐 token 平均绝对奖励——剩余师生差距的滑动度量。

1. **rollout 与路由**：学生生成回答，已知的数学/代码/IF 标签选择一个冻结教师，其评分只算一次并缓存（对学生 top-16 token）。
2. **token 份额均衡**：$w_d^{share}=(1/3)/s_d$。某领域提供的回答 token 越少，其每个 token 的权重越大，加权损失把三分之一预算分给每个领域。
3. **缺口跟随分配**：gap factor = clip($m_d$/mean($m$), 0.05, 20)，$w_d$ = normalize($w_d^{share}$ × gap factor)。

剩余可蒸能力越多的领域分到越多预算；归一化保持 batch 总损失尺度不变。
4. **奖励刷新与 PPO 更新**：刷新逐 token 奖励 $r_t^{(k)}$ = stopgrad(log $p_{teacher}$ − log $p_{student}^{(k)}$) × $\tilde p_{student}^{(k)}$；再乘上该样本所属领域的最终权重 $w_{d(x)}$，然后才计算 PPO 损失。

## 结果：3.50 分 → 0.31 分

### 消融实验

每行在上一行设置上加一个机制。K 是每个 rollout batch 的 PPO minibatch 更新数。

| 配置 | Share | Gap | Refresh | K | 数学 | 代码 | IF | 总分 | Δ |
|---|---|---|---|---|---|---|---|---|---|
| 朴素 M-OPD | — | — | — | 1 | 21.26 | 19.26 | 43.64 | 28.05 | — |
| + token 份额 | ✓ | — | — | 1 | 20.55 | 19.57 | 47.53 | 29.22 | +1.17 |
| + 缺口跟随 | ✓ | ✓ | — | 1 | 21.00 | 19.31 | 49.50 | 29.94 | +1.89 |
| 朴素对照（同设置） | — | — | — | 4 | 21.62 | 19.72 | 46.49 | 29.28 | +1.23 |
| + share + gap | ✓ | ✓ | — | 4 | 23.05 | 21.07 | 47.16 | 30.43 | +2.38 |
| Open-MOPD | ✓ | ✓ | ✓ | 4 | 22.42 | 21.73 | 49.58 | 31.24 | +3.19 |

### 完整结果

总分为数学、代码、IF 三个领域平均值的均值；恢复率以 MixSFT e4 为基准度量 RouteRL 上限的恢复程度。

| 方法 | 数学均值 | 代码均值 | IF 均值 | 总分 | 恢复率 |
|---|---|---|---|---|---|
| SmolLM3-3B-Base | 1.90 | 4.79 | 14.54 | 7.08 | — |
| MixSFT e4 | 17.95 | 17.60 | 41.46 | 25.67 | — |
| RouteRL | 24.24 | 21.73 | 51.08 | 32.35 | 100% |
| RouteOPD | 23.15 | 21.71 | 49.80 | 31.55 | 88.0% |
| RFT | 23.44 | 19.21 | 36.87 | 26.51 | 12.6% |
| MixRL | 21.64 | 18.78 | 46.45 | 28.96 | 49.3% |
| 参数合并-平均 | 19.95 | 19.79 | 43.86 | 27.87 | 32.9% |
| 参数合并-TA | 22.34 | 22.44 | 46.60 | 30.46 | 71.7% |
| 朴素 M-OPD | 21.26 | 19.26 | 43.64 | 28.05 | 35.6% |
| **Open-MOPD** | **22.42** | **21.73** | **49.58** | **31.24** | **83.4%** |

RouteRL 与 RouteOPD 把每个评测样本路由到单独的领域模型，不是单一可部署学生。Open-MOPD 把融合缺口从 3.50 分收窄到 0.31 分，并在一个共享学生上把 RouteRL 上限恢复率从 35.6% 提高到 83.4%。

## BibTeX

```
@article{gao2026openmopd,
  title={Open-MOPD: Diagnosing and Fixing Capability Imbalance in Multi-Teacher On-Policy Distillation},
  author={Gao, Huan-ang and Chi, Haohan and Yan, Yong and Feng, Shiyuan and Wu, Hanlin and Jiang, Zheng and He, Bingxiang and Ma, Wei-Ying and Zhang, Ya-Qin and Zhou, Hao},
  journal={arXiv preprint arXiv:2608.19098},
  year={2026}
}
```