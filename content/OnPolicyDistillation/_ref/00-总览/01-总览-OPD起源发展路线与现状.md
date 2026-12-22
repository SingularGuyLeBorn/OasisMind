---
title: "总览 · On-Policy Distillation：起源、发展路线与当今现状"
source: https://zhuanlan.zhihu.com/p/2037285722151989443
author: 梦貘
---


## On-Policy Distillation (OPD) 与 On-Policy Self-Distillation (OPSD)：起源、分叉与发展路线 综合来源：Thinking Machines Lab Blog · 知乎 OPD 综述 · Qwen3 · MiMo-V2 · DeepSeek-V4 官方技术报告/模型卡 · OPD / OPSD / privileged self-distillation 与 latent reasoning 学术论文
 写作说明：本文的问题框架与研究方向由作者确定；Codex 协助检索、核对论文原文并整理增补内容。第四章 Agent OPD 覆盖 SDAR 及其后续 17 篇工作，方法和实验数字以 2026 年 9 月 9 日下载的 arXiv 版本为准，发布前仍应由作者做最终判断。

### 零、Preliminary：Forward KL 与 Reverse KL——OPD 的理论根基

本节综合自 Emiliano Penaloza et al., “Privileged Information Distillation for Language Models” (arXiv:2602.04942, 2026) 及其配套博客。

该工作提出了 π-Distill 方法，同时也是理解 OPD 中 Forward KL vs Reverse KL 的最佳入门材料。

### 为什么 KL 方向是 OPD 一切讨论的起点

OPD 的目标是让学生模型的输出分布逼近教师。

但”逼近”有两种截然不同的方式，取决于 KL 散度的方向：

Forward KL: KL(教师 || 学生) → Mode-covering（覆盖模式）
Reverse KL: KL(学生 || 教师) → Mode-seeking （寻找模式）
这个选择决定了学生学到什么、丢掉什么、付出什么代价。OPD 用 Reverse KL 不是随意的——它是从 RL-as-inference 框架中数学推导出来的必然结果。

### RL as Variational Inference：Reverse KL

从哪里来RL 的标准目标是最大化期望奖励：

π* = arg max_π E_{y~π(·|x)} [R(y, x)]
但在实践中，直接用这个目标会导致策略熵崩塌（entropy collapse）——模型把所有概率质量堆到一个高奖励输出上，失去泛化能力。 RL-as-inference 换个视角看这个问题。定义目标分布 π* 为一个 reward-tilted 分布： π*(y|x) ∝ π_ref(y|x) · exp(R(y,x) / β)
其中 β 是 KL 正则化系数，π_ref 是初始参考策略（通常是 base model 或 EMA）。

直观理解：π* 是一个”理想分布”——它在 π_ref 的基础上，给高奖励的输出加权，但不偏离参考策略太远。β 越小，奖励的影响越大；β 越大，越接近参考策略。
问题是 π* 的归一化常数 Z(x) 无法计算（需要对所有可能的输出求和）。所以我们参数化一个近似策略 π_θ 去逼近 π。关键在于：**我们只能从 π_θ 采样，不能从 π 采样**——这决定了只能用 Reverse KL： Reverse KL: KL(π_θ || π*) = E_{y~π_θ} [log π_θ(y|x) - log π*(y|x)]
 ↑
 期望在 π_θ（可采样）上取
展开并去除常数项，得到标准 KL 约束的 RL 目标：

max_θ E_{y~π_θ}[R(y, x)] - β · KL(π_θ || π_ref)
 ↑ 最大化奖励 ↑ 不偏离参考策略太远
这里有一个对理解 OPD 至关重要的点：RL 的 KL penalty 项 KL(π_θ || π_ref) 本质上是 Reverse KL——它把 π_ref 当作”目标”（类似于 OPD 中的教师）。当 β > 0 时，策略在奖励最大化和”不远离参考”之间平衡。

### Forward KL = SFT（Off-Policy 蒸馏）

定义：

Forward KL: KL(π_T || π_S) = E_{y~π_T} [log π_T(y|x) - log π_S(y|x)]
 ↑
 期望在教师分布 π_T 上取
因为 π_T 固定，最小化 Forward KL 等价于最大化教师样本上的对数似然： J_SFT(θ) = max_θ E_{y~π_T} [log π_S(y|x)]
这就是标准 SFT（Supervised Fine-Tuning）。相关概念：[[Supervised Fine-Tuning]]、[[Exposure Bias]]。

Forward KL 的行为——Mode-Covering（覆盖模式）： Forward KL 惩罚学生对教师任何 mode 分配过低概率的行为。 教师有 A（60%）、B（30%）、C（10%）三个 mode。 Forward KL 逼迫学生覆盖 A、B、C 全部三个 mode，即使其中某些对最终任务无用。 → 学生分布”摊大饼”，在高维 token 空间中扩散到教师的整个支撑集。 → 优点：多样性高。缺点：学到教师的低质量/噪声输出。
核心风险：学生输出教师不常输出的 token——在 LLM 生成场景中，这意味着学生可能生成教师几乎不会生成的序列，导致事实性错误（hallucination）。

为什么 OPD 不用 Forward KL：Forward KL 的期望在教师分布上取 → 训练数据必须来自教师 → Off-Policy → 学生推理时走的是自己的分布，不是教师的 → distribution mismatch → compounding error。

### Reverse KL = Self-Distillation / OPD（On-Policy 蒸馏）

定义：

Reverse KL: KL(π_S || π_T) = E_{y~π_S} [log π_S(y|x) - log π_T(y|x)]
 ↑
 期望在学生分布 π_S 上取
Reverse KL 的行为——Mode-Seeking（寻找模式）： Reverse KL 只需要学生抓住教师最确定的那个 mode。 教师有 A（60%）、B（30%）、C（10%）三个 mode。 Reverse KL 允许学生把所有概率质量堆到 A 上——对 B 和 C 只给出微量概率。 惩罚 = 学生概率 × log(学生/教师)：学生对 C 给低概率 → 乘以前面的低概率 → 惩罚近乎零。 → 学生”挑选”教师最容易拟合的 mode 进行精确拟合。 → 优点：精确、稳定、不学噪声。缺点：可能挑到低奖励的 mode（非全局最优）。
为什么 OPD 必须用 Reverse KL：

采样约束：OPD 的期望必须在学生分布上取（学生自己生成 rollout）——只有 Reverse KL 能做到
On-Policy：学生在自己实际犯错的位置被纠正 → 无 distribution shift
Mode-Seeking 是 feature 不是 bug（在特定场景下）：教师的低概率 mode 往往是噪声/错误 → Reverse KL 天然过滤
与 RL 统一：Reverse KL 让 OPD 可以直接嵌入 RL 训练管线（同一个 loss 形式）

### Forward KL vs Reverse KL：直观

对比

| 维度 | Forward KL（Off-Policy SFT） | Reverse KL（On-Policy OPD） |
|---|---|---|
| 公式 | KL(教师 ‖ 学生) | KL(学生 ‖ 教师) |
| 采样来源 | 教师分布（固定数据集） | 学生分布（on-policy rollout） |
| 行为 | Mode-covering（覆盖所有 mode） | Mode-seeking（追求单一 mode） |
| 学生分布 | 宽而模糊，覆盖教师所有可能性 | 窄而尖锐，只学教师最确定的部分 |
| 对教师低概率 region | 强制覆盖 → 学到噪声 | 自然忽略 → 过滤噪声 |
| 对高概率 region | 可能欠拟合（分布太分散） | 精确拟合 |
| 多样性 | 高（但可能包含低质量输出） | 低（但输出质量更可控） |
| OOD 风险 | 高（学生可能在教师不去的区域犯错） | 低（学生始终在自身分布上） |
| 训练稳定性 | 高（静态数据集） | 中等（需 on-policy 采样） |
| 适用场景 | 初始化阶段（SFT cold start） | 精细化阶段（OPD/R L） |

可视化直觉（来自 Penaloza et al. 博客的简化 reward space 可视化）： Forward KL (SFT):
 教师分布: ████░░░ ░░███░ ░░░░██
 mode A mode B mode C
 学生分布: ██░░░░░ ░░██░░ ░░░░█░
 ↑ 覆盖全部 mode，但每个都不精确 ↑ Reverse KL (OPD):
 教师分布: ████░░░ ░░███░ ░░░░██
 mode A mode B mode C
 学生分布: █████░░ ░░░░░░ ░░░░░░
 ↑ 只追求 mode A，但精确拟合 ↑

### 从 Reverse KL 到 Reward-Tilted Distillation纯 Reverse KL 自蒸馏有一个核心问题：学生倾向于拟合教师最容易的那个 mode，但这个 mode 可能对应低奖励（即教师也经常犯错的那个输出模式）。

解决方法——Reward-Tilted Reverse KL（Penaloza et al., 2026；Shenfeld et al., 2026）： π*_tilted(y|x) ∝ π_T(y|x) · exp(R(y,x) / β)
 ↑
 在教师分布上乘以奖励的指数项
目标变为： max_θ E_{y~π_θ}[R(y,x)] - β · KL(π_θ || π_T)
 ↑ 往高奖励区域推 ↑ 但不偏离教师
这给出了理解 π-Distill、G-OPD 以及 OPD+ORM 组合的一条统一视角；MiMo-V2 的 MOPD 也把 sampled-token teacher log-ratio 与 outcome advantage 放进同一 on-policy surrogate，但它不是直接实现上面的显式 reward-tilted target。

与标准 RL 的关键区别： 标准 KL-constrained RL 通常使用 outcome/process reward，并用固定的 $\pi_{ref}$ 约束策略漂移。
G-OPD 把 $\log \pi_T/\pi_{ref}$ 解释为 dense implicit reward，再用 $\lambda$ 控制该 reward 与 KL regularization 的相对强度。
在一次 OPD/G-OPD 蒸馏阶段中，$\pi_T$ 与 $\pi_{ref}$ 通常都是固定模型；teacher 不会随着 student 更新自动变强。MiMo-V2 所说的 teacher-student co-evolution 是额外的跨阶段循环：蒸馏后的模型重新进入专项 RL，产生下一轮更强 teacher，再启动下一轮蒸馏。

### 为什么这很重要所有 OPD 变体——从最基础的 Agarwal et al. (2023) 到 MiMo-V2 MOPD 和 DeepSeek-V4 多专家整合式 OPD——都是在 Forward KL 和 Reverse KL 之间的光谱上做选择：

纯 Forward KL ←————————————→ 纯 Reverse KL
 (SFT) (Self-Distillation)
 │ │
 ├─ Off-policy ────────────────── On-policy
 ├─ Mode-covering ─────────────── Mode-seeking
 ├─ 覆盖教师全部模式 ──────────── 精确拟合教师最强模式
 ├─ 学到噪声 ──────────────────── 可能错过高奖励 mode
 └─ 初始化的好选择 ────────────── 精细化的好选择
实践中（Qwen3、MiMo-V2、DeepSeek-V4 等可核验来源中的共同模式）：

Phase 1：Forward KL（SFT on teacher data）→ 初始化，扩展学生支撑集
Phase 2：Reverse KL（OPD on student rollouts）→ 精细化，mode-seeking 到最优解
Phase 3（可选）：Reward-Tilted Reverse KL → OPD + Outcome Reward TESSY（2026.03）提供了 SFT → OPD 之间的中间地带：教师负责能力 token（推理/代码），学生负责风格 token（语气/格式），交替生成既保持推理能力又保持风格一致性的数据。这解释了为什么纯 SFT 会失败——问题不在于 off-policy 本身，而在于风格层面的 distribution mismatch。详见 TESSY——师生协作合成Student-Consistent SFT数据.md。

### 一、雏形：OPD 的思想源头

### 1.1 DAGGER（2010-2011）——交互式模仿学习论文: A Reduction of Imitation Learning and Structured Prediction to No-Regret Online Learning 作者: Stéphane Ross, Geoffrey J. Gordon, Drew Bagnell (CMU) 时间: AISTATS 2011（arXiv 2010）

核心问题：行为克隆（Behavioral Cloning）中，学生策略在专家示范数据上训练 → 部署时遇到训练分布外的状态 → 一个错误导致连锁崩塌（compounding error）。 解决方案——DAGGER（Dataset Aggregation）： 1. 学生策略 rollout，收集自己生成的状态序列
2. 专家对学生的每一步状态标注正确动作
3. 将标注数据加入训练集
4. 迭代 1-3
关键洞察：学生必须在自己诱导的状态分布上被纠正，而非在专家的状态分布上。这正是 13 年后 OPD 的核心逻辑。

### 1.1.1 DIL（2025）——RLHF 本质上是模仿学习的理论证明论文: Xiao et al., “On a Connection Between Imitation Learning and RLHF” 时间: ICLR 2025 · 链接: https://arxiv.org/abs/2503.05079 · OpenReview: https://openreview.net/forum?id=2QdsjiNXgj · 代码: https://github.com/tengxiao1/DIL

这篇论文为 OPD 的 IL 根基提供了严格的数学证明。核心贡献： RLHF 两步 = IL 两个方向： Step 1 (Reward Learning) = Forward KL imitation learning: min_φ KL(π_chosen || π_φ)
Step 2 (RL Step) = Reverse KL knowledge distillation: min_θ KL(π_θ || π_φ) DIL 统一框架: min_θ D_Bregman(π_chosen || π_θ)

OPD 是选择 Reverse KL 作为 Bregman 散度的特例: OPD = DIL with Reverse KL = minθ E{y~π_θ}[log π_θ(y|x) - log π_chosen(y|x)] 对 OPD 的关键启示： OPD 的 on-policy 采样是数学必然（Reverse KL 的期望必须在学生分布上取），不是工程选择
教师只是 π_chosen 的 proxy——更好的教师 = 更接近 chosen 分布，而非更高的 benchmark 分数
不同对齐算法（SFT/OPD/DPO/IPO）本质上是不同 Bregman 散度的选择

详细解读见：DIL与ExPO——从模仿学习视角重述OPD目标.md

### 1.2 GKD / On-Policy Distillation of Language Models（2023-2024）——移植到 LLM论文: On-Policy Distillation of Language Models: Learning from Self-Generated Mistakes 作者: Rishabh Agarwal, Nino Vieillard 等 (Google DeepMind) 时间: arXiv 2023.06 → ICLR 2024 链接: https://arxiv.org/abs/2306.13649

核心贡献——GKD（Generalized Knowledge Distillation）： 将 DAGGER 的 on-policy 范式从 imitation learning 移植到 LLM 知识蒸馏：

| 概念 | DAGGER (2011) | GKD / OPD (2023) |
|---|---|---|
| 领域 | Imitation learning（机器人/RL） | Knowledge distillation（LLM） |
| 学生 | Learner policy | 小模型（student） |
| 教师 | Expert demonstrator | 大模型（teacher） |
| On-policy 数据 | Learner rollout states | Student 自生成的 token 序列 |
| 反馈 | Expert 标注正确动作 | Teacher 提供 logit probabilities |
| 解决的问题 | Distributional shift | Train-inference distribution mismatch |

三个关键创新： On-policy 采样：学生自己生成序列，而非学习教师生成的数据集灵活散度：支持 reverse KL、Jensen-Shannon 等多种散度（标准 KD 仅用 forward KL）RL 兼容：GKD 可自然嵌入 RLHF 训练管线工程上是否必须拿到完整 logits？要区分精确 KL 与 sampled-token 目标。精确计算整个词表上的 $D_{KL}(\pi_S\|\pi_T)$ 确实需要 teacher distribution，通信和显存成本都高；MiMo-V2 等 RL-style 实现则在 student 已采样出的 $y_t$ 上使用 $\log\pi_T(y_t)-\log\pi_S(y_t)$ 作为 token advantage，只需要 teacher 返回这些 sampled token 的逐位置 log-prob。

后者仍需对 student prefix 做 teacher forward，也要求 teacher/student 的 token 序列可共同评分；普通闭源 chat API 若不开放 log-prob，或 tokenizer 无法对齐，仍不能直接用于这种 OPD。

与标准 Off-Policy KD 的本质区别： Off-Policy KD（传统）:
 教师生成数据 → 固定数据集 → 学生模仿
 问题：学生推理时遇到的状态 不在数据集中 → compounding error OPD / GKD:
 学生自己生成 → 教师对学生每一步打分 → 学生被纠正
 优势：学生始终在自己的分布上被评估 → 无 distribution shift

### 1.3 MiniLLM（2023）——Reverse KL 的引入论文: MiniLLM: Knowledge Distillation of Large Language Models 作者: Yuxian Gu 等 (清华) 时间: arXiv 2023.06 → ICLR 2024

从另一个角度论证了 on-policy + reverse KL 的必要性： Forward KL（标准 KD）：mode-covering——学生必须覆盖教师所有输出模式，包括噪声和教师不确定的低概率区域
Reverse KL（MiniLLM/OPD）：mode-seeking——学生只需学到教师最确定的推理路径，避免被教师的噪声分布污染OPD 的 loss 函数由此定型： Reverse KL(学生 || 教师) = Σ 学生(token) × log(学生(token) / 教师(token))
在学生自己生成的前缀上计算

### 二、发展路线：从学术论文到工业范式

### 时间线总览2010-2011 DAGGER (Ross et al.)
 └─ 交互式模仿学习的思想奠基

2023.06 Agarwal et al. / Gu et al. 分别投稿 arXiv
 └─ OPD 与 MiniLLM 几乎同时提出2024.04 ExPO (Zheng et al.): 权重外推免训练对齐
 └─ θ_strong = θ_medium + α · (θ_medium - θ_weak)
 └─ OPD 的一阶近似：OPD ≈ weight-space linear extrapolation 2024.05 ICLR 2024 正式发表
 └─ OPD 作为独立研究方向确立

2024.06 Google Gemma 2 技术报告
 └─ 首个在 production 模型中使用 OPD（9B 模型从更大教师蒸馏） 2025.03 DIL (Xiao et al., ICLR 2025): 理论证明 RLHF = Imitation Learning
 └─ OPD = DIL with Reverse KL → 为 OPD 提供 IL 理论基础
 └─ 教师只是 π_chosen 的 proxy，而非目标本身

2025.05 Qwen3 技术报告 ← 分水岭
 └─ 首个系统性阐述 OPD 的头部实验室报告
 └─ Strong-to-Weak 两阶段蒸馏：SFT → OPD
 └─ 仅需 RL 的 1/10 GPU 时间达到可比推理能力2025.09 RL's Razor (Shenfeld et al.): 在线 RL 比离线 RL 遗忘更少
 └─ 核心论证：on-policy 数据天然防止灾难性遗忘
 └─ 为 OPD 的 on-policy 设计提供了来自 RL 侧的独立理论支撑

2025.10 Thinking Machines Lab Blog
 └─ 最全面的 OPD 工程实践指南
 └─ 数学推理 9-30× 算力节省 + 个性化/持续学习2025.12 MiMo-V2-Flash (小米) 开源
 └─ MOPD：多教师 OPD 首次工业化2026.02 学术论文爆发期开始
 └─ Effective Reasoning Chains：用内在维度量化推理链有效性
 └─ CODI / Coconut 在 latent space reasoning 取得进展

2026.03 论文 2 (Revisiting OPD: Failure Modes) 上线└─ 系统化 OPD 三类失败模式 + 修复方案2026.03 TESSY (Huang et al.): 师生交替生成 Student-Consistent SFT 数据└─ 教师负责能力 token，学生负责风格 token└─ 强教师 SFT 使 Qwen3-8B 退步 -3.25%~-10%，TESSY 逆转至 +6.68%~+11.25%└─ 核心诊断：SFT 失败主因是风格分歧（stylistic divergence），非能力传递失败

└─ 定位 SFT ↔ TESSY ↔ OPD 光谱中间地带：off-policy 全 token → 能力+风格分离 → on-policy 全 token└─ 详见 `TESSY——师生协作合成Student-Consistent SFT数据.md`

2026.04 里程碑月
 ├─ DeepSeek-V4：先训练领域专家，再用 on-policy distillation 统一整合
 ├─ 论文 5 (Tsinghua)：OPD 机制深度分析，分布不可区分性，97-99% 概率质量
 ├─ MAD-OPD：多智能体辩论突破单教师天花板
 ├─ StableOPD / SCOPE：训练稳定性与采样策略改进
 └─ Qwen3.5-Omni：全模态模型技术报告；此处不再作为 OPD 直接证据引用

2026.05 MAD-OPD (arXiv:2605.01347) + 更多跟进研究2026.05 新一波 OPD 论文密集上线├─ Uni-OPD (2605.03677): 统一 LLM/MLLM OPD 框架，双视角 recipe├─ The Many Faces of OPD (2605.11182): 3 类失败机制实证├─ EffOPD (2605.11739): OPD 效率来自 foresight，3x 训练加速├─ Decoupling KL (2605.16826): SFT/DAgger/RL/OPD 统一视角

├─ f-OPD (2605.17862): 首个异步 OPD 规模化方案，freshness-aware├─ EDGE-OPD (2605.23493): Evidence-guided OPD for privileged info└─ TOPD (2606.00305): Trajectory-aware OPD，near-future guidance

2026.06 FiRe-OPD (2606.02684): 轨迹+token 双粒度重加权└─ Strong-to-weak AIME +6.25，Multi-teacher Miner +18.81 2026.06 RLCSD (2606.11709) + OPSDL (2606.26091)└─ OPSD 分支进入“去风格漂移 / 保多样性”阶段2026.05-08 Agentic OPSD 从 SDAR 扩展成独立方法群├─ 2026.05: SDAR 建立“RL 主干 + gated OPSD 辅助项”；StepOPSD 对齐 action-centered step

├─ 2026.06: OPID / ATOD / CRAFT / UCOB 分别推进技能、退火、反事实信用与双向 teacher├─ 2026.07: SEED / MAPD / OVCSD / GRSD 扩展到技能演化、异构教师协议、结果验证与组反思└─ 2026.08: PCSD / ADRS / OCSD / AgentOPSD / BCSD / ICSD / AHEAD / TASPO将问题收敛到信用粒度、teacher utility、outcome anchor 与 loss/advantage/reward 注入位置

2026.05 新一波 Latent Reasoning 论文密集上线
 ├─ RuPLaR (2605.09346): Rule-based priors 引导 latent compression
 ├─ SLT (2605.25745): 选择性 latent——不是所有步骤都压缩
 ├─ Silenced Visual Latents (2605.02735): MLLM latent 推理信号被抑制
 └─ ATP-Latent (2601.21598): RL for active latent planning

### 关键转折点详解

### 转折点 1：Qwen3（2025.05）——OPD 工业化的起点Qwen3 是最早将 OPD 系统化为后训练核心组件的头部实验室报告：

| 阶段 | 内容 |
|---|---|
| Off-Policy SFT | 教师（235B-A22B/32B）在大规模数据集上生成混合思考/非思考输出，学生（0.6B~30B）模仿 |
| On-Policy Distillation | 学生自主生成 rollout，教师对每个 token 给出 logit 反馈，最小化 reverse KL |

关键数据：OPD 仅需完整 RL pipeline 的 1⁄10 GPU 时间，达到可比推理性能。AIME’24 74.4% @ 1,800 GPU hours vs RL 67.6% @ 17,920 GPU hours。

### 转折点 2：MiMo-V2（2025.12）——多

教师 OPD小米将单教师 OPD 扩展为 MOPD（Multi-Teacher On-Policy Distillation）：

Stage 1: SFT → 基础指令遵循
Stage 2: 独立训练 5 个专家教师（Code Agent / Search Agent / Math / General Reasoning / Safety）
Stage 3: MOPD → 学生从自身分布采样；按 prompt x 的领域选择 π_domain(x) Reverse-KL loss:
 L = -E_{y_t~π_student}[log π_domain(x)(y_t|x,y_<t) / π_student(y_t|x,y_<t)]

Sampled-token advantage:

A_t = sg[log π_domain(x)(y_t|x,y_<t) / π_student(y_t|x,y_<t) + α A_ORM]这里的 “Multi-Teacher” 指不同领域 prompt 路由到对应的专项 teacher，不是每个 token 同时对五个 teacher 的 KL 做加权求和。式中的 log-ratio 是 reverse-KL 的 sampled-token 估计，$A_{ORM}$ 提供可验证结果信号，$w_t$ 再处理 training/inference policy 的 importance sampling 与异常 token 过滤。

实现仍需 teacher 对学生已生成 token 给出逐位置 log-prob，但不必传输整个词表的完整 logits；不同 tokenizer 或完全不开放 log-prob 的闭源 teacher 仍无法直接使用这套目标。

核心发现：MOPD 在 on-policy token reward 中整合不同领域专家，避开 weight merge 中常见的能力干扰。学生甚至超越最强单教师：AIME 2025 94.1% vs teacher 93.9%。

### 转折点 3：DeepSeek-V4（2026.04）——多专家整合式 OPDDeepSeek-V4 官方模型卡/技术报告给出的后训练路径更精确地说是：先通过 SFT 与 GRPO/RL 独立培养领域专家，再通过 on-policy distillation 把不同领域能力统一整合到

一个模型中。

这里不应写成“全流程只依赖 OPD”，因为官方说明仍明确包含领域专家的 SFT/RL 培养阶段。

| 维度 | V3.2 | V4 |
|---|---|---|
| 整合方法 | 混合后训练/专家训练 | 领域专家训练后再 OPD consolidation |
| 专家来源 | 单一或少量后训练分支 | 多个领域专家 |
| 蒸馏方式 | Off-policy（教师生成数据→学生 SFT） | On-policy（学生 rollout→教师反馈） |
| KL 方向 | Forward KL | Reverse KL |

DeepSeek-V4 对 OPD 的启示： OPD 更适合做“能力整合”：把已经通过 SFT/RL 发现的领域能力迁移回统一模型
Teacher logits 比 scalar reward 提供更密集的 token 级监督
Reverse KL 的 mode-seeking 倾向适合保持学生模型原有行为分布，同时吸收专家能力

### 三、当今发展现状

### 3.1 OPD 已成为后训练新范式

一个更保守、可核验的判断：

On-Policy Distillation 正在成为后训练中的重要能力迁移工具。从 Qwen3、MiMo-V2 到 DeepSeek-V4，公开技术报告共同指向一个趋势：后训练不再只依赖昂贵的 RL 探索，也越来越重视如何稳定、高效地把已有强模型或领域专家的能力迁移到目标模型中。
OPD 相对于混合 RL 的核心优势：

| 维度 | Mixed RL | OPD |
|---|---|---|
| 能力整合空间 | 参数空间（weight merge）→ 能力干扰 | Logit 空间（KL alignment）→ 无干扰 |
| 信号密度 | O(1) bits/episode | O(N) bits/episode（50-100×） |
| 信号类型 | 稀疏 scalar reward（通常为 trajectory-level） | 稠密 token log-prob / logit feedback；精确 KL 才需要完整分布 |
| 多目标冲突 | 需要调节 KL penalty / reward weights | 可按领域路由 teacher 或组合 teacher 与 ORM，但仍需权重和冲突处理 |
| 灾难性遗忘 | 需要额外机制 | Reverse KL mode-seeking 天然保留已有能力 |
| GPU 成本 | 17,920 GPU h（Qwen3 RL） | 1,800 GPU h（Qwen3 OPD） |

### 3.2 当前主流 OPD 变体

| 变体 | 提出者 | 核心思路 | 适用场景 |
|---|---|---|---|
| Standard OPD | Agarwal et al. (ICLR 2024) | 单教师 → 单学生，token 级 reverse KL | 通用能力迁移 |
| Strong-to-Weak OPD | Qwen3 (2025) | 两阶段：SFT 初始化 + OPD fine-tune | 大模型蒸馏小模型 |
| Multi-Teacher OPD (MOPD) | MiMo-V2 (2025.12) | 按 prompt domain 路由专项 teacher，以 sampled-token log-ratio 与 ORM advantage 联合训练 | 整合多个专项能力 |
| Multi-Expert / Consolidation OPD | DeepSeek-V4 (2026.04) | 多领域专家经 SFT/RL 培养后，通过 OPD 统一整合 | 专家能力整合 |
| MAD-OPD | arXiv:2605.01347 (2026.05) | 多教师辩论驱动的 OPD，突破单教师能力天花板 | Agentic 任务 |
| StableOPD | arXiv:2604.08527 (2026.04) | 解决 OPD 训练中的重复崩溃 | 训练稳定性 |
| SCOPE | arXiv:2604.10688 (2026.04) | 答对/答错轨迹差异化加权 | 样本效率 |
| Uni-OPD | arXiv:2605.03677 (2026.05) | 统一 LLM/MLLM OPD，双视角 recipe（学生 data balancing + 教师 margin calibration） | 跨模态 OPD |
| EffOPD | arXiv:2605.11739 (2026.05) | OPD 效率来自 foresight，自适应外推 3x 加速 | 训练效率 |
| The Many Faces | arXiv:2605.11182 (2026.05) | 3 类 OPD 失败机制实证 + 修复 | 失败诊断 |
| Decoupling KL | arXiv:2605.16826 (2026.05) | SFT/DAgger/RL/OPD 统一框架，KL mixing + entropy-gated curriculum | 统一理论 |
| f-OPD | arXiv:2605.17862 (2026.05) | 首个异步 OPD，freshness-aware control | 长 horizon/异步 |
| EDGE-OPD | arXiv:2605.23493 (2026.05) | Evidence-guided OPD for privileged info internalization | OPSD |
| TOPD | arXiv:2606.00305 (2026.05) | Trajectory-aware OPD，near-future guidance 区分推理分叉 vs 表面差异 | 轨迹级 OPD |
| FiRe-OPD | arXiv:2606.02684 (2026.06) | 轨迹+token 双粒度重加权，strong-to-weak AIME +6.25 | 细粒度 OPD |
| Agentic OPSD / Agent OPD | SDAR 系列 (2026.05-08) | 以环境结果为方向锚点，用技能、未来观测、反思或协议构造 self-teacher，再把稠密信号分配到 token / step / turn / action | 多轮工具使用与长时程 agent RL |

### 3.3 学术界的核心发现（2026 年集中爆发）

### 如何判断 OPD 是否已经拟合不存

在跨模型通用的“loss 降到某个数就算拟合”的阈值。

OPD loss 的绝对值会随 KL 估计方式、temperature、token mask、序列长度和 loss normalization 改变；训练 loss 继续下降，也可能只是 student 更尖锐地追随 teacher、输出变长或多样性收缩。实践中至少同时看五组 held-out 指标：

任务效果：验证集 reward / accuracy / pass@k 是否进入平台期，而不是只看训练集。
师生局部差距：sampled-token log-ratio、KL 或 overlap ratio 是否趋稳；趋近并不自动等于任务更好。
分布健康度：entropy、response length、重复率和 semantic diversity 是否稳定，排除 mode collapse 与 length inflation。
更新稳定性：gradient norm、policy KL、importance ratio 与 clipping fraction 是否出现尖峰或持续漂移。
停止规则：以 held-out task metric 的 patience early stopping 为主，在性能不再提升或开始下降时停止；不要追求训练 loss 的理论零点。

如果目标是“复现 teacher”，可以把验证集 task metric 与 teacher 的同协议结果接近、且 KL/overlap 已稳定作为拟合信号；如果目标是“超过 teacher”，task reward 才是主判据，teacher KL 只能作为约束和诊断。

| 发现 | 来源 | 核心结论 |
|---|---|---|
| OPD 三失败模式 | 论文2 (2026.03) | 不平衡单 token 信号、教师引导在 unknown prefix 不可靠、tokenizer 不匹配 |
| 分布不可区分性 | 论文5 (2026.04) | 同家族 7B 和 1.5B 在学生视角下分布不可区分——更大≠更好教师 |
| 97-99% 概率质量 | 论文5 (2026.04) | OPD 梯度信号源集中在 ~3% 的共享 token——token 空间对齐天然受限 |
| Thinking-Pattern 必须兼容 | 论文5 (2026.04) | OPD 成功的首要条件不是 benchmark 分数高，而是思维模式 overlap |
| 长序列崩塌 | 论文5 (2026.04) | 教师准确率优势从 +0.37 (1K) 退化到 +0.02 (16K)；崩塌从后往前传播 |
| Reverse KL Mode Collapse | 论文7,8 (2026.03) | 学生只学教师最确定的那条路径，失去推理多样性 |
| β=1 限制了 OPD 表现力 | 论文12 (2026.02) | OPD 是 β=1 的 KL-constrained RL 特例——奖励和 KL 必须等权重 |
| 学生可以超越教师 | 论文12 (2026.02) | ExOPD (λ>1) 通过 reward extrapolation 突破教师能力边界——唯一方案 |
| 参考模型选择关键 | 论文12 (2026.02) | Reward Correction: 用教师 pre-RL base 作为 π_ref 提供更准确奖励信号 |
| Online RL Forgets Less | RL’s Razor (2025.09) | On-policy 数据是防止遗忘的关键——为 OPD 的 on-policy 反遗忘特性提供独立理论支撑 |
| Small Model Learnability Gap | 论文3 (ACL 2025) | ≤3B 模型从长 CoT 蒸馏反而退步 |
| Distribution Shift 伤害 CoT | 论文6 (2025.06) | 首次理论证明：分布偏移下 CoT 比不推理更差 |
| 内在维度度量化 CoT | Prasad et al. (2026.02) | 用 intrinsic dimensionality 量化推理链有效性，为 latent/OPD 质量评估提供启发 |

### 3.3.1 论文5 详解：OPD 的机制、条件与边界论文: Li et al. (Tsinghua NLP), “Rethinking On-Policy Distillation of Large Language Models: Phenomenology, Mechanism, and Recipe” 链接: https://arxiv.org/abs/2604.13016 | 代码: https://github.com/thunlp/OPD 规模: 30 页，23 张图，2026 年 4 月
这是迄今为止对 OPD 训练动力学最系统的实证研究。以下是其五个核心发现的详细展开。

### 发现一：OPD 成功的两个必要条件条件 1：思维模式兼容（Thinking-Pattern Consistency）

学生和教师必须共享兼容的”思维模式”——由 top-k token 分布的 Overlap Ratio 衡量： Overlap Ratio = |S_t^p ∩ S_t^q| / k
其中 S_t^p = 学生在 prefix 下的 top-k token 集合
 S_t^q = 教师在 prefix 下的 top-k token 集合
实验证据：Qwen3-1.7B-Base 学生 × 两个 Qwen3-4B 教师：

| 教师类型 | Benchmark 分数 | Thinking Pattern | OPD 结果 |
|---|---|---|---|
| GRPO 训练 | 相近 | 与学生兼容 | ✅ 成功 |
| Non-thinking | 相近 | 与学生差异大 | ❌ 失败 |

核心洞察：benchmark 分数高 ≠ 好老师。overlap ratio 才是预测 OPD 成败的关键指标。 条件 2：教师必须有真正的新能力即使思维模式一致且 benchmark 分数更高，教师必须提供学生在训练中未见过的能力。在两个模型家族（DeepSeek + Qwen）上验证：

| 教师类型 | 效果 |
|---|---|
| Same-pipeline 教师（仅规模放大，相同数据/方法训练） | 改善有限——大模型只是”对相同数据拟合得更好” |
| Post-trained 教师（经过 RL 获得新能力） | 大幅提升，”gap recovery rate” 显著更高 |

核心洞察：更高 benchmark 分数可能只反映”对相同数据的拟合程度不同，而非真正的新能力”。

### 发现二：逆蒸馏实验——分布不可区分性（最令人警醒的发现）实验

设计：用 JustRL-1.5B（经 RL 训练的强大 1.5B）作为学生，逆向蒸馏到更弱的教师。

结果 1：蒸馏到 R1-Distill-1.5B（学生自己 RL 前的 checkpoint） → 学生退化到几乎精确等于 RL 前的性能——”移除了 RL 获得的所有增益” 结果 2：蒸馏到 R1-Distill-7B（同家族更大的模型，benchmark 分数更高） → 训练轨迹与蒸馏到 1.5B 教师几乎完全相同结论：R1-Distill-1.5B 和 R1-Distill-7B 在学生视角下是分布不可区分的（distributionally indistinguishable）。因为 OPD 的 reverse KL 发生在 student-visited states 上——两个教师在这些状态上诱导出几乎相同的局部目标分布。

三层含义： OPD 本质上学的是思维模式——会主动获取教师模式并覆盖学生自己的
Benchmark 性能不能预测 OPD 结果——7B 分数更高但蒸馏无增益
更高 benchmark 分数可能只是”对相同数据的过拟合”，不是真正的能力差异

### 发现三：Token 级机制——97-99% 概率质量的秘密

对比成功 OPD vs 失败 OPD 的动态指标：

成功 OPD（R1-Distill-1.5B ← JustRL-1.5B）： Overlap Ratio 从 ~72% → ~91%（持续上升）
Entropy Gap 持续缩小
Overlap-Token Advantage 趋向零失败 OPD（R1-Distill-1.5B ← R1-Distill-7B）： Overlap Ratio 停滞（从一开始就低）
Entropy Mismatch 从始至终存在最关键的发现：交集 token 承载了师生双方 97-99% 的总概率质量（整个训练过程中保持）。

这意味着 OPD 的梯度信号几乎完全来自 ~3% 的共享高频 token。其余 97%+ 的 token 不参与学习。 因果验证（Ablation）： Overlap Top-k（仅优化交集 token）→ 匹配完整 Student Top-k 的性能
Non-Overlap Top-k（优化对称差集 token）→ 显著更弱自增强动力学（解释为什么低初始 overlap 的训练会陷入停滞）： 某个 token 进入共享高概率区域
 → 被教师偏好
 → Reverse KL 将更多概率质量集中到该 token
 → Overlap Ratio 上升
 → 更多 token 进入共享区域
 → 循环加速
反向同理：低初始 overlap → 梯度信号弱 → overlap 无法提升 → 训练停滞。

### 发现四：两种恢复策略策略 1：Off-Policy Cold Start

Phase 1: SFT on teacher-generated rollouts (off-policy)
 → 提升学生初始 overlap ratio
 → 学生从"教师分布附近"开始Phase 2: 切换到标准 OPD (on-policy)
 → 更高的起点 → 训练轨迹更平滑
 → 最终上限也更高（不止影响早期）
策略 2：Teacher-Aligned Prompt Selection

| 粒度 | 做法 | 效果 |
|---|---|---|
| Template 对齐 | 改用教师后训练的 prompt 模板（如 \boxed{} 替代 “Answer:“） | 三项 benchmark 提升 + overlap ratio 提升 |
| Content 对齐 | 使用教师后训练数据中的 prompt | 效果更强 |

风险警告：Teacher-aligned prompts 会降低学生训练时的 entropy——建议混合分布外 prompt 维持探索能力。

### 发现五：OPD “免费午餐”的代价——长序列不可扩展核心实验：

在 0.5K 到 15K 六种最大生成长度下训练 OPD。

发现： 中等长度（3K, 7K）是最优区间
超过（10K, 15K）→ 性能平台化或下降
“后期崩塌”：Overlap Ratio 急剧下降，学生 Entropy 和梯度范数飙升
崩塌从后往前传播：高 entropy 首先出现在响应末尾 → 逐步向前扩散教师延续能力随前缀深度单调退化：

| 前缀长度 | 教师准确率优势 |
|---|---|
| 1K | +0.37 |
| 4K | +0.21 |
| 8K | +0.11 |
| 16K | +0.02（几乎消失） |

“全局信息量 ≠ 局部可利用性”（最关键的理论洞察）： 成功和失败的教师都产生与 rollout 正确性相关的 token 级奖励（AUROC 0.73 vs 0.75，接近）
但失败的 7B 教师的奖励景观在学生策略周围是局部平坦的 → token 级梯度无效
假设：大教师的 per-token advantage 在序列内各向异性（anisotropic），梯度聚合时相互抵消结论：OPD 在长序列场景下可能无法干净扩展。这对 extended CoT、agentic multi-turn 等场景提出了根本性挑战——token 级 OPD 在长链上不是效率问题，而是可能根本不 work。

### 该论文对 OPD 研究方向的影响这五个发现共同指向一个方向：token 空间本身是 OPD 的瓶颈。

Token 级 OPD 的三个天花板：
 1. 只有 ~3% 的 token 参与学习（97-99% 概率质量发现）
 2. 教师在长序列上不可靠（+0.37 → +0.02）
 3. 更大模型不一定是更好的教师（分布不可区分性） → Latent Space OPD 的三个对应机会：
 1. 连续 latent space 没有离散 token 集 → 100% 的表示维度参与学习
 2. Latent 推理天然适合压缩长链 → 降低有效序列长度
 3. Latent 表示可能提取与模型规模无关的推理结构

### 3.3.2 论文7 详解：OPD 的三类失败模式与修复路径论文: Fu et al., “Revisiting On-Policy Distillation: Empirical Failure Modes and Simple Fixes” 链接: https://arxiv.org/abs/2603.25562 | 博客: http://yuqianfu.notion.site/revisiting-opd | 代码: https://github.com/hhh675597/revisiting_opd 作者: Yuqian Fu, Haohuan Huang, Kaiwen Jiang, Jiacai Liu, Zhuo Jiang, Yuanheng Zhu, Dongbin Zhao 时间: 2026 年 3 月
这篇论文与论文5（Tsinghua）互补：论文5 回答了”OPD 什么时候成功、为什么成功”，这篇回答了”OPD 什么时候失败、为什么失败、怎么修”。两者共同构成了理解 OPD 机制的完整图景。

### 理论分析：Token 级 OPD 的 Bias-Variance TradeoffOPD 的标准实现是 sampled-token OPD——

对每个采样到的 token 计算 reverse KL 的 log-ratio。

但作者指出，这在理论上存在根本性的 tension：

| | Sequence-Level Reverse KL | Token-Level (Sampled) OPD |
|---|---|---|
| 偏差 | 无偏（Unbiased） | 有偏（Biased）——将分布匹配退化为单 token 信号 |
| 方差 | 高方差（worst-case bound 宽松） | 低方差（更紧的 worst-case bound） |
| 实践后果 | 理论上正确但不稳定 | 实践中可用但信号脆弱 |

Future-Reward Coupling 分析（受控合成实验）： 核心发现：future-reward coupling 越强 → 梯度方差越高 → 学习越不稳定。 含义：当前 token 的选择对远期 reward 的影响越大
 → 单 token 的 log-ratio 信号越不可靠
 → 在长推理链中，早期 token 的信号几乎被噪声淹没
 → 解释了为什么 OPD 在长序列上特别脆弱

### 三类典型失败模式失败模式 1：不平衡的单 Token 信号（Imbalanced One-Token Signal）

Sampled-token OPD 在每个位置只评估一个 token（实际采样到的那个）
 → 信号集中在高频 token（占概率质量 97-99%，论文5 验证）
 → 长尾但关键的低频推理 token（如数学符号、逻辑连接词）几乎收不到梯度
 → 学生学会了"看起来像在想"但没学会"真正在想"
失败模式 2：教师引导在学生生成前缀上不可靠这是所有 OPD 变体共同面临的核心矛盾： 学生自行生成 rollout
 → 随着生成进行，前缀逐渐漂移到教师很少访问的区域
 → 教师在这些 OOD 前缀上的 log-prob 评估越来越不可靠
 → 教师给出"垃圾反馈"
 → 学生被垃圾反馈引导，漂移加速
 → 恶性循环 → 训练崩塌
关键洞察：这不是教师的错，也不是学生的错——是 OPD 的结构性矛盾。学生必须走到新区域才能进步，但教师在新区域无法提供可靠指导。

失败模式 3：Tokenizer / 特殊 Token 不匹配失真不同模型的 tokenizer 行为不一致:
 - <think>, </think>, <|assistant|> 等特殊 token
 - 数字的分词方式（"123" vs "1" "2" "3"）
 - 代码缩进、换行符的处理→ 教师和学生对这些 token 的概率评估天然不可比
→ 直接计算 KL 在这些位置引入虚假的梯度信号

### 修复方案：Teacher Top-K Local Support Matching作者提出了一套组合修复策略，核心思想是限制

对齐范围，只在对齐有意义的地方做对齐：

组件 1：Truncated Reverse-KL 标准 Reverse KL: 在整个词表 V 上计算 KL(学生 || 教师)
Truncated Reverse KL: 只在教师支持的 token 集合上计算做法：在每个 prefix，取教师 top-K token，重归一化后计算 KL
效果：排除教师几乎不会生成的 token → 去噪声
组件 2：Top-p Rollout Sampling 标准采样: 学生按照自己的完整分布采样（可能走到教师不支持的区域）
Top-p 采样: 学生仅从累积概率 ≥ p 的 nucleus 中采样

效果: 将 student rollout 约束在教师能可靠评估的区域
代价: 可能限制探索（需要合理选择 p）
组件 3：Special-Token Masking 识别师生 tokenizer 行为不一致的位置
 → 在 loss 计算中 mask 掉这些位置
 → 防止虚假梯度信号
组合效果： 在单任务数学推理和多任务 agentic+math 训练中，该方案实现了 +19.8% 的性能提升（vs 标准 sampled-token OPD），且优化稳定性显著改善。

### 与论文5（Tsinghua）的互补关系

| 维度 | 论文7 (Fu et al.) | 论文5 (Li et al., Tsinghua) |
|---|---|---|
| 核心问题 | OPD 为什么失败？怎么修？ | OPD 什么时候成功？机制是什么？ |
| 理论贡献 | Bias-Variance Tradeoff + Future-Reward Coupling | 两个成功条件 + 分布不可区分性 |
| 关键发现 | 三类失败模式（信号不平衡、教师不可靠、tokenizer 不匹配） | Token 级机制（97-99% 概率质量、overlap 自增强） |
| 修复方案 | Teacher Top-K Local Support Matching（截断 reverse KL + top-p 采样 + 特殊 token masking） | Off-Policy Cold Start + Teacher-Aligned Prompt Selection |
| 共同指向 | Token 空间本身是 OPD 瓶颈 → Latent space 可能绕过这些失败模式 | 同左——长序列崩塌 + 分布不可区分性 → 需要超越 token 的对齐方式 |

### 该论文对研究方向的影响失败模式 2（教师引导在学生前缀上不可靠）是 latent OPD 最强有力的 motivation：

Token 空间的矛盾:
 学生必须在自己的分布上采样（on-policy）
 → 但教师的 token 级反馈只在教师分布附近可靠
 → 学生越进步（分布变化越大），教师越不可靠
 → 这是一个内在矛盾Latent Space 的可能出路:
 → 连续 latent 表示天然比离散 token 更平滑
 → 即使学生的 latent state 偏离教师，教师的 latent 反馈仍然有意义
 → "漂移到 OOD" 在连续空间中可能是一个渐变而非突变

### 3.3.3 论文12 详解：G-OPD —— 超越

教师边界的广义 OPD 框架 论文：Yang et al., “Learning beyond Teacher: Generalized On-Policy Distillation with Reward Extrapolation” (arXiv:2602.12125, 2026.02) 单位：中国人民大学 · Tencent LLM 代码：https://github.com/RUCBM/G-OPD

### 核心贡献这篇工作是 OPD 理论最深入的统一框架之一。

它首先建立了 OPD 与 KL-constrained RL 的等价关系，然后推广出 G-OPD 框架，最后发现 reward extrapolation 可以让学生超越教师的能力边界。

### 一、理论突破：OPD 是 KL-constrained RL 的特例论文通过数学推导证明了 OPD 目标函数可以重写为 RL 形式：

J_OPD(θ) = min_θ E_{x~D, y~π_θ}[ D_KL(π_θ(y|x) || π*(y|x)) ] = max_θ E_{x~D, y~π_θ}[ log π*(y|x) / π_ref(y|x) − D_KL(π_θ(y|x) || π_ref(y|x)) ]
 ↑ ↑
 隐式奖励 r(x,y) KL 正则化 (β=1)
关键洞察： 把教师的 log-prob 与参考模型的 log-prob 的差值定义为 token 级隐式奖励（implicit reward）
标准 OPD 等价于 β=1 的 KL-constrained RL——即奖励和 KL 正则化永远等权重
π_ref 可以是任意模型（不限于学生初始化）——这个自由度此前被完全忽略了

标准 RL:
 r_t = 0 (t=1,...,T−1), Outcome Reward (t=T) ← 稀疏
 β 可调OPD（等价形式）:
 r_t = log π*(y_t|x,y_<t) − log π_ref(y_t|x,y_<t) ← 密集！
 β = 1 (固定，不可调)
OPD 与标准 RL 的两个本质差异： 密集奖励：每个 token 都有有效奖励，而非仅最后 token
β=1 固定：奖励项和 KL 正则项的权重永远相等——这一点限制了 OPD 的表现力

### 二、G-OPD：广义化 OPD 框架基于上述等价关系，论文引入两个新自由度，提出 G-OPD（Generalized OPD）：

J_G-OPD(θ) = max_θ E_{x~D, y~π_θ}[ λ · log π*(y|x)/π_ref(y|x) − D_KL(π_θ(y|x) || π_ref(y|x)) ]
 ↑ ↑
 奖励缩放因子 λ 灵活的参考模型

| 参数 | 标准 OPD | G-OPD | 含义 |
|---|---|---|---|
| λ | 1 (固定) | 可调 | 控制奖励相对 KL 的权重（对应 RL 中的 1/β） |
| π_ref | 任意（被 cancels out） | 任意（有实际影响） | 定义隐式奖励的基线 |

最优解形式： log π_θ(y|x) = λ · log π*(y|x) + (1−λ) · log π_ref(y|x)
 = log π*(y|x) + (λ−1) · (log π*(y|x) − log π_ref(y|x))
这揭示了 λ 的三种工作区间：

| λ 区间 | 名称 | 学生行为 |
|---|---|---|
| 0 < λ < 1 | Reward Interpolation | 学生行为介于 π_ref 和 π* 之间（向教师靠拢但不到达） |
| λ = 1 | 标准 OPD | 学生直接匹配教师分布 |
| λ > 1 | Reward Extrapolation (ExOPD) | 学生在匹配教师的基础上，沿 (π* − π_ref) 方向继续外推 |

### 三、ExOPD（λ > 1）：超越

教师边界这是论文最惊人的发现。

直觉：当 λ > 1 时，G-OPD 不仅要求学生匹配教师，还要求学生额外放大教师相对于参考模型的优势方向： 学生 = 教师 + (λ−1) · (教师 − 参考) 若 λ = 1.25 → 学生 = 教师 + 0.25 × (教师 − 参考)
这意味着学生在教师已经很好的 token 上更加确信，在教师也不确定的 token 上更加远离——学生放大教师的偏好，实现”比教师更教师”。 实验结果（Multi-Teacher Distillation）：

Teacher: Qwen3-4B-Non-Thinking 的领域特化 RL 变体（Math / Code 两个 teacher）

| 方法 | Math Avg (4 benchmarks) | Code Avg (3 benchmarks) | 能否超越教师？ |
|---|---|---|---|
| SFT | 44.3 | 60.8 | ❌ |
| ExPO (weight extrapolation) | 45.0 | 62.6 | ❌ 不可控 |
| OPD | 46.4 | 60.6 | ❌ |
| ExOPD (λ=1.25) | 47.7 | 62.0 | ✅ 唯一超越所有 domain teacher |

Teacher (Math): 46.0 → ExOPD: 48.0 (+2.0，50 步)
Teacher (Code): 61.2 → ExOPD: 62.1 (+0.9) 对比 continued RL——”不是教师训得不够”：

| 方法 | Steps | Avg Acc |
|---|---|---|
| Teacher (Qwen3-4B-RL-Math) | — | 46.0 |
| Teacher + 继续 RL 100 步 | 100 | 46.9 (+0.9) |
| ExOPD | 50 | 48.0 (+2.0) |

给教师额外 100 步 RL 训练只带来 +0.9，ExOPD 用一半步数带来 +2.0——增益来自 reward extrapolation 机制本身，不是”教师训得不够”。 λ 的敏感度：

| λ | 效果 |
|---|---|
| 0.25, 0.5, 0.75 | 学生行为介于 π_ref 和 π* 之间（已验证） [verified: 论文 Fig 3] |
| 1.0 (OPD) | 匹配教师但不超过 |
| 1.25 | 一致最优，所有实验均使用此值 |
| 1.5 | 可能不稳定——过度放大隐式奖励噪声，学生可能 reward hack |

论文建议：固定 λ = 1.25，无需逐任务调参。

### 四、Reward Correction：强→弱蒸馏中的奖励修正

在 strong-to-weak distillation 中，π_ref 有两个选择：

| 选择 | π_ref | 隐式奖励 r = log π*/π_ref | 优劣 |
|---|---|---|---|
| 默认 | π_student_base | log π*/π_student_base | 只需两个模型，但奖励混入师生知识差距噪声 |
| Reward Correction | π_teacher_base（教师的 pre-RL variant） | log π*/π_teacher_base | 奖励=教师 RL 的真正隐式奖励，更准确；但需额外模型 + 更大计算开销 |

核心逻辑： log π*/π_teacher_base = 教师通过 RL 学到的”真正增量”
log π*/π_student_base = 教师增量 + (学生 base − 教师 base) 的交叉项 = 含噪声
在 strong-to-weak 设置中，学生比教师弱 → 学生 base 与教师 base 存在知识差距 → 默认奖励混入了这个差距的噪声Strong-to-Weak 结果（Teacher: Qwen3-30B-A3B-Instruct-2507 → Student）：

| 学生 | SFT | OPD | ExOPD | Δ vs OPD |
|---|---|---|---|---|
| Qwen3-1.7B-Non-Thinking | 13.5 | 23.1 | 25.4 | +2.3 |
| Qwen3-4B-Non-Thinking | 35.1 | 42.6 | 45.3 | +2.7 |

Reward Correction 的额外收益（Teacher: Qwen3-4B-RL → Student: Qwen3-1.7B）：

| Setting | SFT | OPD | ExOPD | ExOPD + Reward Correction |
|---|---|---|---|---|
| Math (4 benchmarks avg) | 22.7 | 27.5 | 28.1 | 28.7 |
| Code (3 benchmarks avg) | 47.0 | 50.5 | 51.3 | 52.3 |

Reward correction 一致提升，但代价明确： 需要访问教师的 pre-RL variant（开源模型通常有，闭源模型没有）
π_teacher_base 比 π_student_base 更大 → 计算 log-prob 成本更高

### 五、ExOPD 训练动态

对比 OPD 的训练曲线:

Training Reward: ExOPD > OPD（验证 reward extrapolation 确实提供了更强学习信号）
 Response Length: ExOPD > OPD（生成更长回复，隐式奖励可能存在长度偏差）
 Entropy: ExOPD > OPD（更高多样性，由更长的回复自然带来）

### 六、与其他论文的互补关系

| 维度 | 论文12 (Yang et al.) | 论文5 (Li et al., Tsinghua) | 论文7 (Fu et al.) |
|---|---|---|---|
| 核心问题 | 如何超越教师边界？ | OPD 什么时候成功？ | OPD 为什么失败？怎么修？ |
| 理论贡献 | OPD = β=1 RL；引入 λ 和 π_ref 两个新自由度 | 两个成功条件 + 分布不可区分性 | Bias-Variance Tradeoff + Future-Reward Coupling |
| 关键发现 | λ>1 的外推可以超越教师；π_ref 选择影响奖励质量 | 97-99% 概率质量；overlap 自增强；长序列崩塌 | 三类失败模式及 Teacher Top-K Local Support Matching 修复 |
| 与 latent OPD 的关联 | λ 与 latent compression 率可能存在统一框架——都是一种”强度调节器” | Token 空间瓶颈 → 需要 latent | Token 空间失败模式 → 需要 latent |

### 七、该论文对研究方向的影响超越教师边界现在有了理论和实验依据：ExOPD 证明了”学生超越教师”不仅可能，而且在 multi-teacher 设置中是唯一可行方案——这与论文5（Tsinghua）”更大≠更好教师”形成互补：教师不必更大，学生也未必不能超越 [opinion]
Multi-Teacher + ExOPD 的组合为方向三（Thinking-Pattern 自适应压缩）提供了新可能性 [opinion]：
 多个领域教师 ──ExOPD──→ 统一学生（超越所有教师） → 如果 latent compression 能消除跨域教师间的 thinking-pattern 差异 → ExOPD 的 reward extrapolation 在 latent space 中可能更有效
Reward Correction 的思路暗示了参考模型选择的关键性：在 latent OPD 中，用教师 base model 的 latent representation 还是学生 base model 的作为参考？这个选择可能与 token 空间中的 reward correction 一样重要 [opinion]
λ 与 latent compression 率的理论对应 [opinion]：
 Token 空间: λ 控制"学多少额外的东西"（extrapolation strength） Latent 空间: 压缩率控制"保留多少信息"（compression strength） → 两者都是一种"强度调节器"，可能存在统一的理论框架
G-OPD 的隐式奖励公式可以直接迁移到 latent space [opinion]：
 Token 空间: r_t = log π*(y_t|x,y_<t) − log π_ref(y_t|x,y_<t) Latent 空间: r_step = MSE(ℓ_student, ℓ_teacher) − MSE(ℓ_student, ℓ_ref) → 用 latent 距离替换 log-prob 差值，ExOPD 可以在 latent space 中运行

### 3.3.4 2026年5-6月 OPD 新论文详解 以下 6 篇论文于 2026 年 5-6 月集中上线，代表了 OPD 研究的最新进展。

详细汇总见 2026年5-6月_OPD与Latent_Reasoning新论文汇总.md。

### FiRe-OPD: Filter, Then Reweight（2026.06） arXiv:2606.02684 | Li et al. | 代码: http://github.com/YuYingLi0/FiRe-OPD
核心贡献：首个联合轨迹级 + token 级双粒度 OPD 框架。

方法：轨迹级硬过滤（按教师 log-prob 丢弃 bottom 20% rollout）+ Token 级软加权（教师置信度 × 学生困惑度 → token weights） 关键发现：轨迹级应硬过滤，token 级应软加权——4 种组合中 Hard轨迹+Soft Token 最优 [verified: Table 6]。高权重 token 集中在推理连接词和元认知提示，蒸馏瓶颈在推理策略选择而非计算执行。Strong-to-weak AIME 2024 +6.25，Multi-teacher Miner +18.81。

### TOPD: Trajectory-aware OPD（2026.05） arXiv:2606.00305 | Jiang et al.
核心贡献：首次将轨迹级引导注入 OPD。发现 ~30% 高 loss token 是假阳性（表层形式差异，非推理分叉，Pearson r=0.126）。

方法：短窗口 OT 距离检测真发散 → OT transport plan 将教师近未来轨迹对齐到学生 → L_traj 关键结果：AIME24: 60.0% → 63.3%，AIME25: 46.7% → 53.3%。核心洞察：推理失败是轨迹级现象，非孤立 token 错误。

### f-OPD: Freshness-Aware Async OPD（2026.05） arXiv:2605.17862 | Chen et al. (PolyU)
核心贡献：首个异步 OPD 规模化方案。staleness = rollout drift + supervision drift 的形式化分解。

方法：样本级 freshness score f_i = (τ+1)^(-1) × exp(-Δ̃) + freshness weighting + rollout-anchored regularization + adaptive refresh 关键结果：保留同步 OPD 94% resolve rate + 1.46× 吞吐，0/5 collapse（Async OPD 3/5）。Coding-agent lag=8 时性能下降 ~40%。

### Decoupling KL and Trajectories（2026.05） arXiv:2605.16826 | Zhao et al.
核心贡献：prefix source × KL direction 双轴解耦 → 4 种目标统一 SFT/DAgger/Offline RL/OPD。

梯度恒等式：Forward KL = cross-entropy；Reverse KL = REINFORCE with dense log-ratio reward 关键发现：Forward-heavy KL mixing 保精度+防 entropy collapse；Entropy-gated length curriculum Avg@k +3.6, Pass@k +5.8；最佳 RL 初始化是 Forward KL 而非 reverse KL。

### The Many Faces of OPD（2026.05） arXiv:2605.11182 | Zhu et al.
核心贡献：系统测绘 OPD/OPSD 成败条件，3 类失败机制。

3 类失败：(1) Teacher-Student Distribution Mismatch——教师从学生 prefix 继续后准确率 62.1% → 46.0%；(2) Biased TopK Reverse-KL Gradients——截断破坏梯度抵消；(3) OPSD PI-Free Policy Aggregation——instance-specific PI 下更强教师反而更差。 修复：Stop-gradient TopK KL + RLVR-adapted teacher + SFT stabilization。与论文5/7 形成 OPD 失败机制三部曲。

### Uni-OPD: Unified OPD for LLMs & MLLMs（2026.05） arXiv:2605.03677 | Hou et al. (15 authors)
核心贡献：首个跨 LLM/MLLM 统一 OPD 框架。双视角 recipe。

方法：学生侧 Data Balancing（离线难度感知 + 在线正确性感知）+ 教师侧 Margin Calibration（Margin Shift > Margin Mask） 关键发现：OPD 效率远超 RL（~1000 步 vs 数万步）；教师价值源于能力差距而非绝对强度；推理能力蒸馏是模态无关的；多教师能力干净融合且相关能力互相强化。MLLM 多教师 Math +3.1，强到弱 1.7B Code +3.6。

### EDGE-OPD: Evidence-Guided OPD for Privileged Information（2026.05） arXiv:2605.23493 | Lazaridis et al.
核心贡献：首个将 privileged information 与 OPD 结合，针对 OPSD（On-Policy Self-Distillation with privileged info）场景。

问题：标准 OPD 假设教师在所有位置都更优。但在特权信息蒸馏中，教师的优势仅在 privileged info 相关的 token 子集上存在——学生在特权 token 上需要教师引导，但在普通 token 上教师不比学生强。 方法：(1) Guided rollouts：教师用 privileged context 引导生成方向；(2) Evidence masking：只在 privileged context 确实支撑当前 token 预测的位置计算 KL loss，其他位置让学生自由采样。

与论文7 的互补：论文7 的失败模式 2（教师引导在学生前缀上不可靠）在特权信息场景下的表现——EDGE-OPD 的 evidence masking 直接解决。

### EffOPD: OPD Efficiency from Foresight（2026.05） arXiv:2605.11739 | Cai et al.
核心贡献：解释 OPD 训练效率的根本来源，实现 3x 训练加速。

核心发现——Foresight Hypothesis：OPD 的成功不是因为 token 级 KL 信号密集，而是因为在训练极早期就建立了稳定的参数更新轨迹——高 gradient alignment 的训练 run 一致收敛更好。 方法：检测到梯度方向持续一致时，沿当前方向自适应加速外推（类似 momentum 加强版），3x 加速不牺牲最终性能。 与 ExOPD 的关联：ExOPD 是推理时的 reward extrapolation（λ>1），EffOPD 是训练时的 update extrapolation。两者都基于”沿当前方向继续走”的直觉。

对实践者的启示：OPD 训练的前几百步是”黄金窗口”——此时建立的梯度方向决定最终收敛质量。

### 3.3.5 2026年4月 OPD 论文快速扫描 以下论文于 2026 年 4-5 月上线，与论文5（Tsinghua）和 DeepSeek-V4 同期，代表了 OPD

在 agents、稳定性和数据效率等方向上的探索。

原先列入的一条“离线 OPD”错引已核实为无关论文并移除。

### MAD-OPD: 多智能体辩论驱动的 OPD（2026.04-05） arXiv:2605.01347
核心贡献：突破单教师能力天花板——当单个最强教师也达不到目标时，多教师通过辩论产生超越任何单一教师的监督信号。

问题：单教师 OPD 天然上限 = 教师自身能力边界（论文5 分布不可区分性指向同一结论）。MOPD 多教师融合也受限于各教师在自身领域内的上限。 方法：(1) 多教师独立生成响应；(2) 教师间多轮辩论——critique 其他教师的响应并 refine 自己的输出；(3) 提取 debate consensus（比单教师更可靠）和 disagreement（标记能力边界）。 与 ExOPD 的关系：ExOPD 通过 reward extrapolation 超越单教师，MAD-OPD 通过 debate 超越单教师。组合（MAD + ExOPD）是未来方向。

### StableOPD: 解决 OPD 重复崩溃（2026.04） arXiv:2604.08527
核心贡献：诊断并修复 OPD 特有的训练崩溃模式——学生陷入重复生成循环。

修复方法：(1) Entropy floor：对学生 logits 施加最小熵约束；(2) Token repetition penalty；(3) Adaptive KL temperature：检测到 entropy 急剧下降时降低 KL weight。 与论文7 的关系：论文7 的失败模式 1（不平衡单 token 信号）是 repetitive collapse 的诱因——StableOPD 在训练层面防御，论文7 在信号层面修复。

### SCOPE: 差异化轨迹加权 OPD（2026.04） arXiv:2604.10688
核心贡献：答对和答错的 rollout 需要不同的 OPD 策略——Sample-Conditioned Weighting。

方法：答对轨迹轻度 KL（微调不破坏已有能力），答错轨迹重度 KL（强教师引导纠正方向），部分正确轨迹在错误分叉点重度 KL。 与 FiRe-OPD 的对比：SCOPE 决定哪些 trajectory 更重要（outcome 加权），FiRe-OPD 决定 trajectory 内部哪些 token 更重要（双粒度加权），两者互补。

### 3.3.6 Latent Space Reasoning 关键论文快速扫描 Latent space reasoning 是解决 OPD token 空间瓶颈最

有希望的方向。

详细分析见 研究方向_Latent_OPD.md。以下扫描 4 篇关键论文。

### Coconut: 首次连续 latent 空间推理（ICLR 2025） arXiv:2412.06769 | Meta FAIR
证明了 LLM 可在连续 latent 空间中执行推理步骤。在特定层将离散 token 替换为连续 latent thought，若干步后再解码回 token。

对 OPD 的启示：如果推理可在 latent space 中完成，OPD 也可在 latent space 中进行——绕过 token 空间 97-99% 概率质量瓶颈（论文5）。

### CODI: 自蒸馏压缩 CoT 到连续空间（EMNLP 2025） arXiv:2502.21074
首个将知识蒸馏引入 latent reasoning：学生 hidden state 通过 MSE loss 对齐到教师生成完整 CoT 后的 hidden state。

对 OPD 的启示：CODI 本质是 off-policy hidden state 蒸馏。改为 on-policy（学生在自生成 latent rollout 上对齐教师 hidden state），就是 Latent OPD 雏形。局限：非逐步推理，本质捷径学习。

### CoLaR: 动态 latent 压缩长推理链（NeurIPS 2025） arXiv:2505.16552
动态决定哪些步骤压缩到 latent、哪些保留 token。高确定性步骤走 latent（快速），低确定性步骤保留 token（精确）。

对 OPD 的启示：最接近论文5 提出的”Latent OPD 解决 token 瓶颈”的具体框架——gating 判断高确定性时在 latent space 中做 OPD，低确定性时走标准 token OPD。

### SLT: 选择性 latent 思考（2026.05） arXiv:2605.25745
模型用自身不确定性决定压缩——高信心压缩，低信心保留 token。-58.4% chain length，仅 -2.8% accuracy，+22.7% over prior latent baselines。

对 OPD 的启示：论文5 的发现（只在 ~3% token 上收到有效梯度）+ SLT 的发现（~60% 步骤可安全压缩）→ OPD 只在 ~40% 不可压缩关键步骤做 token KL，其余用 latent MSE——最优雅的 token 瓶颈解决方案。 完整 latent reasoning 论文列表见 §4 参考文献 L1-L11。系统分析见 研究方向_Latent_OPD.md。

### 3.3.7 OPSD 分支：

从外部教师 OPD 到自教师/特权上下文蒸馏 本节的硬引用只使用已核验到 arXiv 官方页的论文：Self-Distilled Reasoner (2601.18734)、SDPO (2601.20802)、On-Policy Context Distillation (2602.12275)、Privileged Information Distillation / π-Distill (2602.04942)、CRISP (2603.05433)、RLSD (2604.03128)、OGLS-SD (2605.12400)、EDGE-OPD (2605.23493)、SDAR (2605.15155)、ROSD (2605.28014)、RLCSD (2606.11709)、OPSDL (2606.26091)。

完整条目见 §4 的 S1-S13。

### OPSD 为什么会出现OPD 的基本

设定是：学生 $\pi_\theta$ 在自己的 on-policy rollout 上生成轨迹，教师 $\pi_T$ 在这些 student-visited states 上提供 token-level supervision。

GKD 把 DAGGER 式 on-policy 数据聚合移植到 LLM KD，MiniLLM 则系统分析了 reverse KL 在 LLM 蒸馏中的作用，这构成了 OPD 主线的技术底座 [P2][P3]。早期 OPD 默认教师是外部强模型、领域专家或多教师 ensemble；这适合 strong-to-weak 能力迁移，但在 2026 年的推理、代码和 agent 任务里出现了四个新压力：

外部教师不总是可得或可靠。强教师成本高、可能闭源、可能 tokenizer / thinking pattern 不兼容；即使 benchmark 更强，也未必能在学生真实访问到的 prefix 上给出可靠局部目标。Revisiting OPD 与 Rethinking OPD 都把 teacher-on-student-prefix 不可靠、局部 token 信号失衡、长序列退化列为 OPD 的核心失败源 [A7][A8]。训练期常有 privileged information，但推理期不能依赖它。

数学题的 verified reasoning trace、代码任务的编译错误、agent 的 tool trace / retrieved skill、长上下文中的相关片段，都可以在训练时帮助模型；部署时如果继续把这些额外信息塞进 prompt，就不再是“内化”，而变成 retrieval / tool-augmented inference。OPSD 的目标是把这些训练期信息蒸馏进无特权上下文的 student [S1][S3][S5][S9]。

RLVR 的 reward 太稀疏。RLVR 只知道整条 trajectory 是否成功，难以告诉模型哪一步、哪个 token 造成错误。SDPO 把 rich textual feedback 转成 self-teacher 的 token-level 分布差异，RLSD 则进一步把 RLVR 的可靠方向和 self-distillation 的细粒度幅度分开 [S4][S7]。推理策略还需要压缩和稳定。CRISP 表明 self-policy distillation 不只用于答案正确性，也可以把冗长推理压缩成更短策略；这把 OPSD 从“学会”扩展到“以更合适的推理形态学会” [S6]。

因此 OPSD 不是另起炉灶替代 OPD，而是 OPD 的一个特化分支：当 teacher 不再是独立外部模型，而是同一模型、历史模型或参考模型在额外信息条件下形成的 self-teacher / teacher branch 时，就进入 OPSD。 这个分支继承 OPD 的 on-policy rollout + token-level KL 骨架，但把研究重点从“找更强 teacher”转向“构造、校准和过滤 teacher signal” [S1][S3][S8][S12]。

### 从 OPD 到 OPSD 的形式化转向标准 OPD 可以写成：

$$\mathbb{E}_{y\sim\pi_\theta(\cdot|x)} \left[ D_{\mathrm{KL}}\left( \pi_\theta(\cdot|x,y_{<t}) \;\|\; \pi_T(\cdot|x,y_{<t}) \right) \right].$$

如果 $\pi_T$ 是外部强模型，就是常规 OPD [P2][P3]。如果把 teacher 改成：

$$\pi_T(\cdot|x,c^+,y_{<t}) = f(\pi_\theta,\pi_{\mathrm{ref}},c^+,R,\text{self-reflection}),$$

其中 $c^+$ 是训练期可见、推理期不可见的 privileged context，$R$ 是 verifier / environment feedback / reward，那么 teacher 就是 self-derived teacher。此时训练仍然发生在学生自己的 rollout 上，所以它仍然是 on-policy；变化只在 teacher signal 的来源和可信性假设 [S1][S3][S5]。 这条转向可以概括为：

外部教师 OPD-> privileged/context distillation-> 同源 teacher branch 的 OPSD-> calibrated / gated / evidence-masked / reflective / contrastive OPSD代表性节点： Self-Distilled Reasoner / OPSD：同一模型同时扮演 student 和 teacher；student 只看问题，teacher 额外看到 verified reasoning trace，在 student rollout 上做 per-token divergence，这是 OPSD 命名和基本形式的直接来源 [S3]。

π-Distill / OPSD：从 privileged information 角度研究同一模型里的 PI-conditioned teacher 与 unconditioned student；OPSD 在这里是 reverse-KL penalty 版本，强调训练期 PI 的参数内化 [S1]。OPCD：把 context distillation 和 on-policy distillation 连接起来，让 student 在自己的轨迹上向 context-conditioned teacher 学习，覆盖经验知识蒸馏和系统提示蒸馏 [S5]。

SDPO：把 privileged context 从参考答案推广到 rich textual feedback，例如 runtime error、judge evaluation、tool output，用 self-teacher 把这些反馈转成 token-level 信用分配 [S4]。CRISP：把 self-policy distillation 用到 reasoning compression；同一模型在 “be concise” 条件下给出 teacher logits，student 在自己的 rollout 上做 reverse KL，说明 OPSD/self-distillation 也可以服务推理长度压缩 [S6]。

RLSD / OGLS-SD：RLSD 认为只依赖 privileged self-teacher 会有信息泄漏和长期不稳定，主张 RLVR 决定更新方向、self-distillation 决定 token-level 更新幅度；OGLS-SD 则用 outcome-guided logit steering 校准 privileged teacher logits [S7][S8]。

### OPD 与 OPSD 的区别和联系

| 维度 | OPD | OPSD |
|---|---|---|
| 上位关系 | 总框架：student rollout + teacher token feedback [P2][P3] | OPD 的自蒸馏 / 特权上下文特例 [S1][S3] |
| teacher 来源 | 外部强模型、领域专家、多教师 ensemble、reward-tilted policy [A9][A13] | 同一模型/历史模型/冻结参考模型在 privileged context、feedback、reflection 或 hint 条件下的 teacher branch [S1][S3][S4][S5] |
| teacher 优势 | 通常假设教师整体更强或更专门 | 教师不一定整体更强，只是在某些信息条件或 token 子集上更有信息 [S9][S12] |
| 主要目标 | 能力迁移、强到弱蒸馏、多专家整合、teacher calibration | 内化训练期信息，把 sparse reward / rich feedback 变成 dense guidance，并压缩或稳定推理策略 [S4][S6][S7] |
| 主要风险 | teacher 在 student prefix 上 OOD；tokenizer / thinking pattern 不匹配；长序列退化 [A7][A8] | self-teacher 的负信号不可靠；privileged context 带来风格漂移、全局分布偏移、信息泄漏或多样性收缩 [S7][S9][S12][S13] |
| 常见 loss 处理 | 全响应或 token-level KL，后来加入 entropy / trajectory reweighting / adaptive target | evidence mask、gap gate、reflection-localized suffix KL、correct-vs-wrong hint contrast、diversity monitor [S9][S10][S11][S12][S13] |
| 推理期依赖 | 通常不需要 teacher | 通常也不需要 c^+；目标是把 c^+ 的有用行为内化进参数 [S1][S5] |
| 代表论文 | GKD、MiniLLM、Revisiting OPD、Rethinking OPD、Survey/G-OPD 等 [P2][P3][A7][A8][A9][A13] | Self-Distilled Reasoner、π-Distill、SDPO、OPCD、EDGE-OPD、SDAR、ROSD、RLCSD、OPSDL [S1][S3][S4][S5][S9][S10][S11][S12][S13] |

一句话说：OPD 问“学生走到哪里，如何向教师学”；OPSD 问“当教师就是带额外信息的自己时，哪些自教师信号值得学、学到哪里为止”。

### 为什么 OPSD 很快又分化出 gated / masked / contrastive 路线早期 OPSD 的直觉很诱人：teacher branch 多看了正确答案或反馈，似乎就应该

在所有 token 上更好。

但 2026 年的后续工作共同说明，这个假设太粗：

EDGE-OPD 发现 privileged context 会全局改变模型行为，不只改变目标 token；因此只应在 evidence-supported token 上蒸馏，并用 guided rollout 确保 student 能覆盖特权信息相关区域 [S9]。SDAR 发现多轮 agent 中负向 teacher-student gap 不一定可信，可能来自 skill 检索失败或状态漂移；因此把 OPSD 作为 GRPO 的 gated auxiliary objective，只强化正向 endorsement，软处理 teacher rejection [S10]。

ROSD 发现 reference-conditioned OPSD 容易模仿训练域参考轨迹，并覆盖已经正确的 prefix；因此先生成 corrective idea、定位 first erroneous span，再只在错误后缀上蒸馏 [S11]。RLCSD 发现正确 hint 诱导的 teacher-student gap 大量落在 style token 而非 task-bearing token 上；因此引入错误 hint 做对比，把 correct/wrong hint 共同诱发的 privilege-induced style drift 扣掉 [S12]。

OPSDL 进一步指出 sampled demonstrations 会降低 rollout diversity，并使 pass@k 曲线变平，提醒 OPSD 不能只看 pass@1 或平均准确率，还要监控 entropy、semantic diversity 和 OOD 策略覆盖 [S13]。

这些方法的共同结论是：

$$\text{dense supervision} \neq \text{full-response supervision}.$$

OPSD 的核心不是“自己教自己”这个口号，而是要回答三个过滤问题： 信号来自哪里：verified trace、rich feedback、tool trace、retrieved skill、short context、corrective reflection？[S1][S3][S4][S5][S10][S11]
信号是否可信：teacher branch 是真的更知道，还是只是被 privileged context 带偏？[S7][S8][S9][S12]
信号作用在哪些位置：全 response、错误后缀、evidence-supported token、positive-gap token，还是 contrastive task-bearing token？[S9][S10][S11][S12][S13]

### 对 OPD 发展路线的定位OPSD 的出现，说明 OPD 的研究重点从“找一个更强 teacher”扩展到“构造一个更可信的 teacher signal”。

这也是 OPD 发展到 2026 年后的重要分叉：

常规 OPD 继续解决 strong-to-weak、多教师整合、teacher calibration、异步 rollout、trajectory-aware guidance [A9][A10][A13]。
OPSD 解决 privileged information internalization、rich feedback credit assignment、agent skill internalization、自反思纠错、contrastive 去风格漂移和多样性保持 [S1][S4][S9][S10][S11][S12][S13]。
两者共享 on-policy 采样与 reverse-KL / token-level feedback 的骨架；区别在于 teacher 的来源、可信性假设和 loss mask 的设计 [P2][P3][S3][S9]。

对 OPD_Latent_Space 这条线来说，OPSD 也给 latent OPD 一个直接启发：如果 token-level self-teacher gap 容易被风格 token、参考轨迹和错误负信号污染，那么未来的 latent OPSD 更应该把 privileged signal 路由到 hidden state、latent step、tool-state transition 或 error-localized span，而不是无差别对齐整条文本 [S9][S11][S12][S13]。

### 3.4 仍未解决的问题

| 问题 | 严重程度 | 可能的方向 |
|---|---|---|
| Token 空间瓶颈（97-99% 概率质量只在 3% token） | 高 | Latent space OPD（连续空间无 token 限制） |
| 长序列不可扩展（>10K 崩塌，教师准确率退化到 0） | 高 | 多步 latent rollout 减少有效序列长度 |
| 更大≠更好教师（分布不可区分） | 中高 | Latent space 可能提取规模无关的推理结构 |
| OPSD 自教师信号污染（privileged context 带来风格漂移、全局分布偏移或不可靠负信号） | 高 | evidence masking、gap gating、reflection localization、contrastive OPSD |
| OPSD 输出多样性收缩（sampled demonstrations 形成自强化收缩） | 中高 | diversity-preserving OPSD、group-residual mean、entropy/behavior diversity 监控 |
| Agent 信用粒度错位（terminal reward、token supervision 与 executable action 不在同一级） | 高 | step/turn/action aggregation、belief revision、mean-preserving outcome credit redistribution |
| Privileged view 方向不固定（skill/replay/hint 在局部状态可能比 plain policy 更差） | 高 | return-routed bidirectional teacher、matched-view residual、influence calibration、verified continuation |
| PI 流水线成本被隐藏（skill analyzer、纠错 hint、MAS 协议生成、environment continuation） | 中高 | 分离报告 rollout、teacher forward、analyzer 与环境交互成本；做端到端 wall-clock/compute 对照 |
| Agent benchmark 闭环（大量结果集中在 ALFWorld/WebShop/Search-QA） | 中高 | unseen environment、动态工具 schema、长 horizon 与 noisy verifier 压力测试 |
| Reverse KL mode collapse（推理多样性丧失） | 中 | Entropy-aware adaptive KL |
| Thinking-pattern 兼容性（跨家族蒸馏困难） | 中 | 自适应压缩率调和 thinking-pattern 差异 |
| Off-policy cold start 退化（SFT 初始化后策略漂移） | 低中 | On-policy 数据混合 + iterative OPD |
| 计算成本（仍需 on-policy 采样 + 教师推理） | 低 | EffOPD、teacher-logit cache、speculative distillation |

### 3.5 OPD 与其他技术的关系Post-training 技术栈（2026 年 8 月现状）:

Pre-training (通用能力)│Mid-training (领域知识)│┌─────────┴─────────┐│ SFT (指令遵循) │ ← 仍然必要，off-policy└─────────┬─────────┘│┌─────────┴─────────┐│ Reasoning RL │ ← 探索新策略（搜索语义空间）│ (GRPO / DeepMath) │└─────────┬─────────┘│┌─────────┴─────────┐│ OPD ← 这一层 │ ← 整合能力、防遗忘、廉价放大

│ (整合 RL 结果) │ ├─ Multi-Teacher → 多专家融合│ │ ├─ Consolidation → 专家能力整合│ │ ├─ Standard → 通用蒸馏│ │ └─ Agentic OPSD → 用 PI 给多轮决策分配信用└─────────┬─────────┘│┌─────────┴─────────┐│ General RL │ ← 对齐人类偏好（可能仍是 RLHF/DPO）└───────────────────┘OPD 与 RL 的分工：

RL = 搜索（在已有策略空间中随机变异，”碰运气”发现新策略）
OPD = 教学（一旦好策略被发现，廉价高效地教会其他模型）
RL 烧钱找答案，OPD 省钱教答案——DeepSeek-V4 的公开说明更适合解读为：先用 SFT/RL 培养领域专家，再用 OPD 做统一能力整合OPD 与 Latent Space Reasoning 的结合机会： Latent OPD 直接解决 token 空间的 97-99% 瓶颈
多步 latent rollout 可能解决长序列崩塌
Latent CKA 可能弥合 thinking-pattern 不兼容问题
详见 §3.3.6 对本路线图内 latent reasoning 关键论文的分析
详见：研究方向_Latent_OPD.md

### 四、Agent OPD：

从 Agentic OPSD 到长时程决策信用分配 本节把 SDAR 之后的 17 篇工作统称为 Agentic OPSD / Agent OPD。

这是为了描述一条研究谱系，不表示每篇论文都使用完全相同的术语。它们共同研究的是：在多轮 agent 的 on-policy 轨迹上，如何让带 privileged information 的 teacher branch 提供稠密监督，并减少 teacher signal 与环境结果在更新方向上的冲突。TASPO、AHEAD、AgentOPSD 等方法显式保留 outcome sign；SDAR、MAPD 等 auxiliary-loss 路线则保留 RL 主干，但不自动保证逐 token 梯度与 RL 一致 [S10][S16-S30]。

### 4.1 定义与边界：为什么 Agent OPD 不是“把普通 OPD 的序列拉长”单轮推理的输出可以近似看成一段固定文本；多轮 agent 的第 $k$ 个动作会改变环境，环境再返回新观测，后续策略访问到的状态由此前全部动作共同决定。

令一条轨迹为：

$$\tau_i=(s_{i,1},a_{i,1},o_{i,1},\ldots,s_{i,K_i},a_{i,K_i},o_{i,K_i}), \qquad R_i=R(\tau_i).$$

GRPO 一类 outcome-based RL 根据组内终局回报计算序列优势：

$$A_i^{\mathrm{GRPO}} = \frac{R_i-\operatorname{mean}_{j\in G}R_j} {\operatorname{std}_{j\in G}R_j+\epsilon}.$$

同一条轨迹里的所有动作通常继承同一个 $A_i^{\mathrm{GRPO}}$。成功轨迹中的绕路动作和关键动作都被奖励，失败轨迹中已经做对的前置步骤也一并受罚，这就是长时程 agent 的 credit assignment 缺口 [S14][S26][S30]。 OPSD 为学生实际生成的 token 增加一个 privileged self-teacher 对照。对第 $k$ 个 turn 的第 $t$ 个 token，记：

$$\Delta_{i,k,t} = \operatorname{sg}\!\left[ \log \pi_{\theta}^{+}(y_{i,k,t}\mid s_{i,k}^{+},y_{i,k,<t}) - \log \pi_{\theta}(y_{i,k,t}\mid s_{i,k},y_{i,k,<t}) \right],$$

其中 $s^+$ 比 $s$ 多了 retrieved skill、未来 observation、纠错 hint、成功经验或反思等训练期信息，$\operatorname{sg}$ 表示 teacher 分支停止梯度。$\Delta>0$ 只说明 privileged branch 更支持学生已经采样出的这个 token；它没有自动回答这个 token 是否导致了最终成功，也没有说明应该把多少 trajectory reward 分给它 [S10][S28][S30]。

因此 Agentic OPSD 的方法差异可以压缩成四个设计问题：

| 设计问题 | 要回答什么 | 典型选择 |
|---|---|---|
| privileged signal 从哪里来 | teacher 比 student 多看了什么 | retrieved skill、future observation、corrective hint、成功/失败组反思、闭源教师协议 |
| 信用分到哪一级 | 环境真正执行和评价的单位是什么 | token、action-centered step、turn、完整 action、trajectory |
| 谁决定 teacher 是否有用 | “teacher 更支持”是否等于“策略应朝该方向更新” | gap gate、局部持续性、RL surrogate influence、同状态 return、成功续写 verifier |
| 信号从哪里进入优化 | privileged signal 改变哪一条计算通路 | auxiliary loss、advantage reshaping、reward shaping、rollout/协议构造 |

### 4.2 SDAR：Agent OPD 谱系的共同起点SDAR 保留 GRPO 作为主干，把 OPSD 降为 gated auxiliary objective。

它对 sampled-token gap 使用 sigmoid gate：

$$g_{i,k,t}=\sigma(\beta\Delta_{i,k,t}), \qquad \ell_{i,k,t}^{\mathrm{SDAR}}=g_{i,k,t}\Delta_{i,k,t}.$$

正 gap 获得更大的蒸馏权重，负 gap 被软衰减。这个不对称设计来自 agent 场景中的具体观察：negative-gap token 超过一半，而负 gap 既可能表示动作确实不好，也可能来自 skill 检索失败、skill 使用错误或多轮状态漂移。SDAR 在 Qwen2.5/Qwen3、ALFWorld/WebShop/Search-QA 上相对 GRPO 分别报告最高约 +9.4、+10.2、+7.0 个点，并避免了直接叠加 GRPO+OPSD 的训练不稳定 [S10]。

SDAR 解决了“不要平等相信正负 gap”，但留下三个更深的问题。第一，gap 衡量 teacher trust，不衡量该方向对当前 RL objective 的 utility；第二，token 级支持不等于 action 级 outcome credit；第三，skill-conditioned branch 可能局部弱于 no-skill branch，固定 teacher 方向会把较差行为蒸馏给较好行为 [S18][S28][S30]。多数后续论文围绕这三个缺口展开；ATOD 进一步处理 OPD/RL 的训练阶段调度，MAPD 则处理闭源异构 teacher 无法直接提供 token logits 的接口问题 [S16][S20]。

### 4.3 信用粒度：把终局回报重新分给 step、turn 与 action

| 方法 | 它认为 SDAR/GRPO 缺了什么 | 具体机制 | 论文中的关键证据 |
|---|---|---|---|
| StepOPSD [S14] | 整条 response 内混有 action、observation 与 reasoning，逐 token 蒸馏和环境 action 边界错位 | 先按 action-centered step 切轨迹，再用 hindsight-enriched context 重打分；把 step 内 token gap 变成保号、带局部 clipping 的 advantage shaping | ALFWorld Heat 79.1%、PickTwo 95.0%、TriviaQA 61.6%；小 \alpha_{clip} 普遍更稳，但最优混合强度依任务而变 |
| CRAFT [S17] | realized trajectory 上的 \Delta_t 是回顾性且 sign-blind，无法估计“如果走兄弟路径会怎样” | 免费复用 GRPO 已采样的 G-1 条 sibling rollouts 做 importance-weighted counterfactual token credit；再用非对称控制器联动蒸馏与 reference-KL，并按信用符号切换 KL 极性 | 不增加环境 rollout；三个组件都有 master switch，关闭时 loss 与 gradient 可恢复为基线的 byte-identical 结果 |
| GRSD [S22] | 外部技能可能与当前策略能力不匹配，也可能只是某条轨迹的偶然细节 | 对同 prompt 的成功/失败 rollout 分别自反思，合成 policy-native 的 DO/AVOID group guidance；stop-gradient self-teacher 用它给各 turn 重分配轨迹优势 | 多环境、多模型规模上整体优于对照，并报告更好的 unseen-task 泛化；它仍依赖反思文本确实提取到可复用差异 |
| ADRS [S24] | auxiliary distillation loss 与 RL credit 通路分离，teacher 分数没有直接成为 reward | 先在每个 step 内把 privileged token score 中心化为零和信号，再用“teacher confidence 与 return 的组内关联”构造 TVA gate，最后把 shaped token reward 送回 GRPO/GiGPO 的 reward→advantage 通路 | Qwen2.5-3B 的 ALFWorld 平均 94.5，论文对照中 SDAR 为 84.4、GRPO 为 75.0；优势并未在所有模型和任务上同样扩大 |
| AgentOPSD [S26] | 每个 turn 的局部 gap 仍是孤立分数，没有表达此前证据已经把成功概率推到哪里 | 将 turn 内 gap 聚合为 e_k，在 log-odds 空间递归更新成功支持度，再用边际 belief revision 分配 turn credit | 7B ALFWorld 为 89.1；改成 per-token 累积、去掉递归、去掉 outcome sign、去掉组成功率先验时分别降到 85.9、82.8、80.5、78.9 |
| AHEAD [S29] | routine step 和真正错误 step 需要的 privileged information 不同 | 所有 step 的 teacher 都看环境反馈；只在错误 step 再加入 LLM corrective hint，失败轨迹才进入这条 hindsight 流水线；信号以有界方式重加权 GRPO | 7B 相对 GRPO 在 ALFWorld +13.3、WebShop +11.0；额外收益依赖错误定位和 hint 质量 |
| TASPO [S30] | fine-grained supervision 仍可能不是 fine-grained credit，token 不是环境执行单位 | 从已验证成功的 sibling experience 提取并对齐 decision-applicable PI；在完整 executable action 上聚合 likelihood shift，转成正、有界、轨迹均值为 1 的权重 w_k，令 \widetilde A_{i,k}=A_i^{\mathrm{GRPO}}w_{i,k} | 三个 agent benchmark 上较 GRPO 平均 +10.6%；3B ALFWorld 86.3 vs 74.2。action-level 相比 token-level 为 86.3 vs 79.7，且跨 seed 方差更小 |

AgentOPSD 的递归尤其说明“局部 gap”和“序贯信用”不是同一个量。其核心状态更新可以写成：

$$e_k=\sum_{t=1}^{T_k}\Delta_{k,t}, \qquad c_k=\gamma c_{k-1}+e_k, \qquad B_k=\sigma\!\left(\operatorname{logit}(B_0)+c_k\right),$$

$$\Delta B_k=B_k-B_{k-1}, \qquad B_0=\operatorname{clip}\!\left(\frac{\#\text{success}}{G},\epsilon,1-\epsilon\right).$$

$e_k$ 表示本轮带来的新证据，$B_k$ 表示结合历史后的相对成功支持度，而不是经过校准的成功概率；$\Delta B_k$ 才表示这一轮对当前判断造成了多少边际修正。论文还要用 terminal outcome 的符号对 $\Delta B_k$ 再对齐，因为“相信会成功”与“最后确实成功”仍然是两件事 [S26]。

### 4.4 Teacher 校准：值得信不等于

对当前更新有用

| 方法 | 校准对象 | 具体机制 | 论文中的关键证据 |
|---|---|---|---|
| OVCSD [S21] | teacher 对学生动作的离线打分未经环境验证 | 把失败 student rollouts 组织成 prefix tree，在共享失败前缀上调用 teacher 继续行动；只保留真正得到成功 outcome 的 continuation，再做 comparative distillation | 相对最强 skill-free baseline，ALFWorld 最高 +29.7、WebShop 最高 +5.4；代价是需要额外 teacher-environment interaction |
| PCSD [S23] | 单点 gap 对采样噪声敏感，整 step 共用权重又过粗 | 在自适应局部窗口内对 teacher-favoring signal 做指数衰减聚合，再用趋势和 sigmoid 得到连续 token weight；只有持续出现的局部支持才被放大 | 论文报告 ALFWorld 相对 GRPO 提升 15.6⁄13.3 点、相对 SDAR 提升 6.2⁄5.5 点；有效性依赖“可靠支持具有局部持续性”这一假设 |
| OCSD [S25] | future-observation replay 同时引入了格式、未来 action scaffold 等混杂因素 | 构造结构完全一致的 Full view 和 Observation-Ablated view，只把真实未来 observation 替换为固定占位文本；两者相减得到 observation residual，并只在高不确定 step 调制 token update | 对局部环境错误的 AUROC：Ablated 0.464、Full 0.654、residual 0.707，说明做差比直接相信完整 replay score 更贴近 observation 的有效部分 |
| ICSD [S28] | gap gate 只问 teacher 是否支持，没有问沿这个方向走会不会改善 RL surrogate | 对每个 token 沿 teacher 指示方向做输出坐标扰动，取 u_t=\left.\frac{\partial J_t(\varepsilon)}{\partial\varepsilon}\right|_{0} 的一阶 Taylor 系数；批内 CDF 把它变成有界权重，并在每个 action turn 内保持原有 auxiliary mass | 7B ALFWorld 94.5→96.1，WebShop score 88.4→93.1；teacher-supported mass 落在 objective-opposed token 上的比例从 60.1% 降到 37.8%，且不增加模型前向 |

ICSD 的诊断把“trust”和“utility”拆开了。$\Delta_t>0$ 回答的是 teacher 是否更支持 token；$u_t>0$ 回答的是沿 teacher 方向微调该 token，当前 importance-weighted RL surrogate 是否会上升。两者可同时为正，也可能符号冲突；因此仅按 $\Delta_t$ 排权重会把大量监督预算花在与 RL 目标相反的位置 [S28]。

### 4.5 技能演化：技能不是静态提示，而是可学习、可检验的 teacher view

| 方法 | 技能从哪里来 | 如何蒸馏 | 关键边界 |
|---|---|---|---|
| OPID [S15] | 从当前策略已完成的轨迹中事后提炼；episode-level skill 记录全局流程，step-level skill 记录关键状态的局部决策 | critical-first routing：关键 step 优先用局部 skill，其余位置回退到 episode skill；旧策略分别在原始/skill-enhanced context 下重打分，与 outcome advantage 联合更新 | 不需要固定外部 SkillBank，但 skill analyzer 是否正确识别关键 step 会直接影响 teacher context |
| SEED [S19] | 策略持续对新轨迹做 reflection，生成并刷新 hindsight skill | skill-conditioned 与 plain branch 在同一 on-policy 轨迹上形成 gated self-distillation；hindsight guidance 随策略能力共同演化 | 相比一次性抽取技能，它处理了 policy 更新后旧指导过时的问题；同时引入了 evolving policy 与 analyzer-generated skill 之间的非平稳性和额外分析成本 |
| UCOB [S18] | 同时维护 task-level 与 anchor-state skill，并保留 skill/no-skill 两种 rollout view | 在同任务、同 anchor state 内比较 return-to-go；哪一侧 return 更高，哪一侧就是该状态的临时 teacher，蒸馏方向可以 skill→no-skill，也可以反向 | 1.7B 上 ALFWorld 65.6→89.1、WebShop 61.7→79.7；训练中 no-skill→skill 更常见，直接否定了“检索到技能就应固定当 teacher”的假设 |
| BCSD [S27] | 在原始技能之上维护 policy-dependent Meta-Skill，同时构造删去通用部分的 Pruned-Skill view | Meta-Skill 增强视图与 Pruned-Skill 精简视图提供互补 gap，聚合后按 token 重缩放 GRPO advantage；Meta-Skill 随 validation window 刷新 | 它明确保留外部技能及其可检查、可编辑性，目标是提高 skill utilization，不是把 SkillBank 完全蒸馏掉；论文 7B ALFWorld 报告 83.6（+3.1） |

这条路线最重要的变化是 teacher 不再是一个固定模型身份，而是同一策略在某个局部状态下更有效的 context view。UCOB 甚至允许 teacher 方向反转：当 $G^+(\tilde s)<G^0(\tilde s)$ 时，no-skill view 应纠正 skill-conditioned view。privileged information 因此只提供候选解释权，环境 return 才提供局部裁决权 [S18]。

### 4.6 训练与接口：阶段退火和异构 Teacher 协议化

| 方法 | 它解决的系统问题 | 具体机制 | 论文中的关键证据 |
|---|---|---|---|
| ATOD [S16] | OPD 前期收敛快却受 teacher ceiling 限制；GRPO 能越过 teacher，但稀疏奖励导致冷启动慢 | 用 A_t=\kappa(s)A_t^{\mathrm{OPD}}+\rho(s)A_t^{\mathrm{GRPO}} 做平滑退火：前期 teacher bootstrap，后期 reward exploration；T-DUR 再以 turn-level disagreement 与 uncertainty 的 Soft-OR 给蒸馏分量加权 | 三个模型规模的平均成功率较 OPD +4.16、较 GRPO +23.62、较对应 teacher +2.16；硬切换 OPD→GRPO 低于平滑联合训练 |
| MAPD [S20] | 闭源 teacher 没有 logits，且与开源 student 的 tokenizer 不同，token KL 没有共同坐标系；直接模仿自由文本又会复制风格和冗长 | 离线 multi-agent system 负责分解问题、搜索、修复失败并抽取 evidence，最后压成包含 task type、reasoning plan、grounding facts 的 style-normalized JSON protocol；训练时只把协议给 student 的 privileged branch，再与 RL 联合优化 | 七个 QA benchmark 平均成功率：Qwen3-1.7B 为 39.4%、4B 为 44.4%；协议解决的是异构接口，不等于恢复了闭源 teacher 的完整 token distribution |

### 4.7 十七篇论文形成的共同结论把

这些方法按优化落点重新排一次，会比按论文名字记忆更清楚：

| privileged signal 的落点 | 代表方法 | 它保留了什么 | 新增风险 |
|---|---|---|---|
| auxiliary distillation loss | SDAR、PCSD、ICSD、UCOB、MAPD | RL objective 仍是主干，teacher signal 可单独关掉 | loss coefficient、teacher mass 与 RL gradient 可能冲突 |
| advantage reshaping | StepOPSD、AgentOPSD、AHEAD、TASPO、BCSD、GRSD | outcome advantage 的符号或平均尺度可以显式保留 | credit granularity 与归一化方式决定方差和偏差 |
| native reward shaping | ADRS | 直接复用 GRPO/GiGPO 的 reward→advantage 管线 | shaped reward 若与 return 负相关会污染原始排序，因此必须有可靠性门 |
| rollout / counterfactual / verified continuation | CRAFT、OVCSD | teacher 判断能接受 sibling 或真实环境结果检验 | 需要额外计算、环境交互或更复杂的组内对齐 |
| training schedule | ATOD | 前期模仿效率与后期 reward exploration 可以连续切换 | 退火时间和 teacher ceiling 依任务而变 |

这批工作没有证明某一种 gate 或 granularity 普遍最优。它们更稳定的共识是： 多数后续方法试图让 environment outcome 决定方向。 teacher gap、skill、observation 或 reflection 更适合决定轨迹内部“哪里多学、哪里少学”，不应轻易覆盖 verified outcome 的正负语义。TASPO/AHEAD/AgentOPSD 对此有显式保号设计；auxiliary-loss 方法仍需额外检查与 RL gradient 的兼容性 [S18][S24][S26][S28-S30]。

信用单位应靠近可执行决策。 环境评价完整 action/turn，逐 token 信号容易混入措辞噪声；但完全退回 trajectory 又失去局部性。StepOPSD、AgentOPSD 与 TASPO 分别给出 step、turn、action 三种折中 [S14][S26][S30]。Privileged context 不是 oracle。 skill 可能检索错，未来观测 replay 会带来 scaffold confound，LLM hint 也可能定位错。UCOB、OCSD、ICSD 和 OVCSD 分别用 return、matched-view residual、RL influence 与真实 continuation outcome 重新裁决 [S18][S21][S25][S28]。

“蒸馏进入哪里”决定算法性质。 同一个 teacher-student gap 放在 auxiliary loss、advantage 或 reward 中，会改变它与 clipping、KL regularization、group normalization 的耦合方式，不能把所有方法都笼统写成“给 GRPO 加一个蒸馏 loss” [S14][S17][S24][S30]。

### 4.8 实际选型：先看缺少哪一种证据

有可靠 terminal verifier，但不知道哪一步关键：优先比较 StepOPSD、AgentOPSD、TASPO；如果 GRPO group 已经有高质量 sibling rollouts，再考虑 CRAFT。
有技能库，但技能质量随状态变化：UCOB 比固定 skill→no-skill 蒸馏更符合问题；需要让技能随策略更新时，再看 OPID、SEED、BCSD。
teacher gap 看似可信，但训练仍与 RL objective 冲突：ICSD 直接测 utility；若问题来自 future-observation replay 的混杂，OCSD 更对症。
早期 OPD 很快、后期撞上 teacher ceiling：ATOD 的退火比硬切 OPD→GRPO 更有针对性。
teacher 闭源、logits 不可得或 tokenizer 不兼容：MAPD 先把轨迹转成结构化协议；这属于 representation bridge，不能假装成精确 logit distillation。
能让 teacher 真正在环境里续写并验证：OVCSD 的 outcome-verified continuation 比离线打分更强，但计算与交互成本也更高。

### 4.9 证据边界与局限

这些论文大量复用 ALFWorld、WebShop 与 Search-QA，但模型家族、group size、训练步数、skill source、是否使用 GiGPO、是否允许外部 analyzer 都不一致。

跨论文的 89.1、94.5 或 +29.7 不能直接排成统一排行榜；可信的比较优先看同一论文内部、同 backbone、同数据与同预算的 controlled baseline。

多数方法还把 PI 生成成本放在 RL update 之外：技能提炼、错误定位、LLM corrective hint、多智能体搜索协议和 verified continuation 都可能比一次 teacher forward 更贵。论文报告“无额外 rollout”或“零额外前向”时，只能说明某个优化组件没有增加该项成本，不代表完整数据/PI 流水线免费。 最后，这套范式依赖可验证 outcome。若环境只能给噪声 reward，或者成功标准无法自动判定，那么“outcome 决定方向、teacher 只分配局部信用”的安全阀本身就会失效；这仍是 Agentic OPSD 从基准环境走向开放世界 agent 的核心障碍。

### 五、完整参考文献与链接 本章按 OPD 主线 与 OPSD 分支 分开

记录。

P/T/A 表保留常规 OPD：外部强教师、多教师、工业模型蒸馏、OPD 机制分析与改进。S 表单独记录 OPSD / privileged self-distillation：teacher 来自同一模型、历史模型或参考模型在训练期额外上下文、反馈、hint、reflection 条件下形成的 teacher branch。两者共享 on-policy rollout + token-level KL 骨架，但引用时不要混写。

### 共用入口：博客 / 综述 / 在线资源

| # | 标题 | 链接 | 时间 | 说明 |
|---|---|---|---|---|
| B1 | Thinking Machines Lab: On-Policy Distillation | https://thinkingmachines.ai/blog/on-policy-distillation/ | 2025.10 | 最全面的 OPD 工程实践指南，本文核心来源 |
| B2 | 知乎：从技术报告看 On-Policy Distillation 的崛起 | https://zhuanlan.zhihu.com/p/2031101471563962191 | 2026.01 | OPD 成为后训练新范式的全景分析 |
| B3 | Penaloza et al.: Understanding Self-Distillation and Privileged Information Distillation | https://emilianopp.github.io/Privileged-Information-Distillation-and-Self-Distillation/ | 2026.02 | Forward KL vs Reverse KL 的最佳入门（本文 Preliminary 来源） |
| B4 | AwesomeOPD (GitHub) | https://github.com/thinkwee/AwesomeOPD | 持续更新 | OPD 论文与技术报告合集 |
| B5 | Awesome Latent Space Reasoning | https://github.com/YU-deep/Awesome-Latent-Space | 持续更新 | Latent space 推理论文合集 |

### OPD 主线：创始论文、工业化与机制改进

### OPD 创始论文（思想源头）

| # | 论文 | 链接 | 会议/时间 | 贡献 |
|---|---|---|---|---|
| P0 | DIL: Xiao et al., “On a Connection Between Imitation Learning and RLHF” | arXiv: https://arxiv.org/abs/2503.05079; OpenReview: https://openreview.net/forum?id=2QdsjiNXgj | ICLR 2025 | RLHF=IL 理论证明；DIL 统一框架；OPD = DIL with Reverse KL |
| P1 | Ross et al., “A Reduction of Imitation Learning and Structured Prediction to No-Regret Online Learning” (DAGGER) | https://arxiv.org/abs/1011.0686 | AISTATS 2011 | OPD 的思想源头：交互式模仿学习 + on-policy 数据聚合 |
| P2 | Agarwal et al., “On-Policy Distillation of Language Models: Learning from Self-Generated Mistakes” (GKD) | https://arxiv.org/abs/2306.13649 | ICLR 2024 | OPD 开创性工作：将 DAGGER 移植到 LLM KD，引入 on-policy + reverse KL |
| P3 | Gu et al., “MiniLLM: Knowledge Distillation of Large Language Models” | https://arxiv.org/abs/2306.08543 | ICLR 2024 | Reverse KL 在 LLM 蒸馏中的首次系统分析 |

### OPD 旗舰模型技术报告（工业化里程碑）

| # | 模型 | 链接 | 时间 | OPD 用法 |
|---|---|---|---|---|
| T1 | Gemma 2 (Google) | https://arxiv.org/abs/2408.00118 | 2024.06 | 首个在 production 中使用 OPD 的模型，9B 从更大教师蒸馏 |
| T2 | Qwen3 (Alibaba) | https://arxiv.org/abs/2505.09388 | 2025.05 | 分水岭报告：首个系统性阐述 Strong-to-Weak OPD，仅 1⁄10 GPU 时间达 RL 同等性能 |
| T3 | MiMo-V2-Flash (Xiaomi) | https://github.com/XiaomiMiMo/MiMo-V2-Flash | 2025.12 | MOPD（多教师 OPD）：按 prompt domain 路由专项 teacher，以 token log-ratio + ORM advantage 联合训练；学生超越最强单教师 |
| T4 | GLM-5 (Zhipu/Z.ai) | https://arxiv.org/abs/2602.15763 | 2026.02 | GLM-5 技术报告；强调 DSA、异步 RL 与 agent RL，不再作为跨阶段 OPD 证据 |
| T5 | DeepSeek-V4-Pro (DeepSeek) | https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro | 2026.04 | 领域专家经 SFT/RL 培养后，通过 on-policy distillation 统一整合；Codeforces 3206 |
| T6 | Qwen3.5-Omni (Alibaba) | https://arxiv.org/abs/2604.15804 | 2026.04 | 全模态技术报告；此处仅作模型背景，不再作为 OPD 直接证据 |

### OPD 机制分析与改进（学术论文）

| # | 论文 | 链接 | 时间 | 核心发现 |
|---|---|---|---|---|
| A1 | Li et al., “Small Models Struggle to Learn from Strong Reasoners” | https://arxiv.org/abs/2502.12143 | ACL 2025 | ≤3B 模型从长 CoT 蒸馏反而退步，Mix Distillation 方案 |
| A2 | Yin et al., “Data Shifts Hurt CoT: A Theoretical Study” | https://arxiv.org/abs/2506.10647 | 2025.06 | 首次理论证明 distribution shift 下 CoT 比不推理更差 |
| A3 | Shen et al., “Merge-of-Thought Distillation” | https://arxiv.org/abs/2509.08814 | 2025.09 | 不同学生需要不同教师，不存在万能教师 CoT |
| A4 | Jin et al., “Entropy-Aware On-Policy Distillation of Language Models” | https://arxiv.org/abs/2603.07079 | 2026.03 | Reverse KL 导致 mode collapse，entropy-aware 自适应方案 |
| A5 | Wu et al., “Rethinking Kullback-Leibler Divergence in Knowledge Distillation for Large Language Models” (AKL) | https://arxiv.org/abs/2404.02657 | COLING 2025 | 自适应组合 Forward + Reverse KL |
| A6 | “Reasoning Path Divergence” | https://arxiv.org/abs/2510.26122 | 2025 | 提出 RPD 度量化 CoT 推理路径间的语义距离 |
| A7 | Fu et al., “Revisiting On-Policy Distillation: Empirical Failure Modes and Simple Fixes” | https://arxiv.org/abs/2603.25562 | 2026.03 | OPD 三类失败模式：不平衡单 token 信号、教师引导不可靠、tokenizer 不匹配 |
| A8 | Li et al. (Tsinghua), “Rethinking On-Policy Distillation of Large Language Models: Phenomenology, Mechanism, and Recipe” | https://arxiv.org/abs/2604.13016 | 2026.04 | OPD 机制最系统分析：两条件、分布不可区分性、97-99% 概率质量、长序列崩塌 |
| A9 | Song et al., “A Survey of On-Policy Distillation for Large Language Models” | https://arxiv.org/abs/2604.00626 | 2026.04 | OPD 综述：三维分类法 + 开放问题 |
| A10 | MAD-OPD: Breaking the Ceiling in OPD via Multi-Agent Debate | https://arxiv.org/abs/2605.01347 | 2026.05 | 多教师辩论驱动 OPD，突破单教师能力天花板 |
| A11 | StableOPD / “Demystifying OPD: Length Inflation and Stabilization Strategies for Large Language Models” | https://arxiv.org/abs/2604.08527 | 2026.04 | 解决 OPD 训练中的长度膨胀、重复饱和与 truncation collapse |
| A12 | SCOPE: Signal-Calibrated On-Policy Distillation Enhancement with Dual-Path Adaptive Weighting | https://arxiv.org/abs/2604.10688 | 2026.04 | 区分答对/答错轨迹的双路径自适应加权策略 |
| A13 | Yang et al., “Learning beyond Teacher: Generalized On-Policy Distillation with Reward Extrapolation” (G-OPD / ExOPD) | https://arxiv.org/abs/2602.12125 | 2026.02 | OPD = β=1 RL 特例；引入 λ 和 π_ref → G-OPD 框架；ExOPD (λ>1) 可突破领域教师边界；Reward Correction 提升 strong-to-weak 蒸馏 |
| A14 | ExPO: Zheng et al., “Model Extrapolation Expedites Alignment” | https://arxiv.org/abs/2404.16792 | 2024.04 | 权重外推免训练对齐；θ_strong = θ_medium + α·(θ_medium - θ_weak)；与 OPD 的关系应视为类比/启发而非直接 OPD 论文 |
| A15 | TESSY: Huang et al., “How to Fine-Tune a Reasoning Model? A Teacher-Student Cooperation Framework to Synthesize Student-Consistent SFT Data” | https://arxiv.org/abs/2604.14164 | 2026.03 | 师生交替生成 SFT 数据；教师能力 token + 学生风格 token；强教师直接 SFT → 退步 -10%，TESSY → +11%；揭示风格分歧是 SFT 失败主因 |

### OPSD 分支：Privileged / Context / Self-Distillation 本表与 OPD 主线分开：

这里的 teacher signal 主要来自同源模型在训练期额外上下文、反馈、hint、reflection 或 sample demonstration 条件下形成的 teacher branch。

S2 是一般 self-distillation 前置工作，不直接等同于 OPSD；S3/S1 之后才是明确的 OPSD / privileged-context OPSD 主线；S14-S30 是 SDAR 之后的 Agentic OPSD 扩展。

| # | 论文 | 链接 | 时间 | OPSD 角色 | 核心发现 |
|---|---|---|---|---|---|
| S1 | Penaloza et al., “Privileged Information Distillation for Language Models” (π-Distill) | https://arxiv.org/abs/2602.04942 | 2026.02 | PI-conditioned teacher / unconditioned student | 提出 π-Distill，并把 OPSD 作为 reverse-KL penalty 版本；训练期 privileged information 可被蒸馏到无 PI student |
| S2 | Shenfeld et al., “Self-Distillation Enables Continual Learning” | https://arxiv.org/abs/2601.19897 | 2026.01 | OPSD 前置/相邻自蒸馏 | demonstration-conditioned self-teacher 让模型在学习新技能时减少遗忘 |
| S3 | Zhao et al., “Self-Distilled Reasoner: On-Policy Self-Distillation for Large Language Models” | https://arxiv.org/abs/2601.18734 | 2026.01 | OPSD 命名与基本形式 | 同一 LLM 作为 teacher/student；teacher 看 verified trace，student 只看问题，在 student rollout 上做 per-token divergence |
| S4 | Hübotter et al., “Reinforcement Learning via Self-Distillation” (SDPO) | https://arxiv.org/abs/2601.20802 | 2026.01 | rich-feedback OPSD | 将 runtime error、judge evaluation、tool output 等文本反馈转成 dense self-distillation 信号，缓解 RLVR 信用分配稀疏 |
| S5 | Ye et al., “On-Policy Context Distillation for Language Models” | https://arxiv.org/abs/2602.12275 | 2026.02 | context-conditioned teacher | 连接 context distillation 与 OPD，让 student 在自己的轨迹上向带上下文 teacher 学习 |
| S6 | Sang et al., “CRISP: Compressed Reasoning via Iterative Self-Policy Distillation” | https://arxiv.org/abs/2603.05433 | 2026.03 | self-policy compression | 同一模型在 concise 条件下产生 teacher logits，用 reverse KL 把冗长推理压缩为短策略 |
| S7 | Yang et al., “Self-Distilled RLVR” | https://arxiv.org/abs/2604.03128 | 2026.04 | RLVR + OPSD 分工 | 指出 privileged self-teacher 会有信息泄漏和长期不稳定；RLVR 决定方向，self-distillation 决定 token-level 幅度 |
| S8 | Yang et al., “OGLS-SD: On-Policy Self-Distillation with Outcome-Guided Logit Steering for LLM Reasoning” | https://arxiv.org/abs/2605.12400 | 2026.05 | teacher-logit calibration | 用成功/失败 on-policy trajectories 的 outcome contrast 校准 privileged teacher logits |
| S9 | Lazaridis et al., “EDGE-OPD: Internalizing Privileged Context with Evidence Guided On-Policy Distillation” | https://arxiv.org/abs/2605.23493 | 2026.05 | evidence-masked OPSD | guided rollout + evidence mask，只在 privileged evidence 支持当前位置 token 时蒸馏 |
| S10 | Lu et al., “Self-Distilled Agentic Reinforcement Learning” (SDAR) | https://arxiv.org/abs/2605.15155 | 2026.05 | agentic gated OPSD | 多轮 agent 中将 OPSD 作为 gated auxiliary objective；强化 teacher-endorsed positive-gap tokens，软处理负 gap |
| S11 | Zhao et al., “ROSD: Reflective On-Policy Self-Distillation for Language Model Reasoning across Domains” | https://arxiv.org/abs/2605.28014 | 2026.05 | reflection-localized OPSD | corrective idea + first erroneous span + suffix KL，避免 full-response reference imitation 和 valid-prefix overwrite |
| S12 | Pan et al., “RLCSD: Reinforcement Learning with Contrastive On-Policy Self-Distillation” | https://arxiv.org/abs/2606.11709 | 2026.06 | contrastive OPSD | correct/wrong hint 对比，扣除 privileged hint 诱发的 style drift，保留 task-bearing token 信号 |
| S13 | Nicolicioiu et al., “On-Policy Self-Distillation with Sampled Demonstrations Reduces Output Diversity” | https://arxiv.org/abs/2606.26091 | 2026.06 | OPSD 失败模式/多样性风险 | sampled demonstrations 会降低 rollout diversity、压平 pass@k，提示 OPSD 需监控 entropy 与策略多样性 |
| S14 | Yanfei Zhang et al., “StepOPSD: Step-Aware Online Preference Self-Distillation for Agent Reinforcement Learning” | https://arxiv.org/abs/2605.27140 | 2026.05 | step-level credit | 按 action-centered step 聚合 hindsight teacher gap，以保号 shaping 重分配 GRPO advantage |
| S15 | Shuo Yang et al., “OPID: On-Policy Skill Distillation for Agentic Reinforcement Learning” | https://arxiv.org/abs/2606.26790 | 2026.06 | hierarchical hindsight skill | 从同策略轨迹提炼 episode/step 两级技能，critical-first routing 后做同策略重打分与蒸馏 |
| S16 | Qitai Tan et al., “ATOD: Annealed Turn-Aware On-Policy Distillation for Multi-Turn Agentic Tasks” | https://arxiv.org/abs/2606.27814 | 2026.06 | OPD/RL annealing | 前期 teacher bootstrap、后期 reward exploration；T-DUR 以 turn disagreement 与 uncertainty 调蒸馏权重 |
| S17 | Zibin Meng et al., “CRAFT: Counterfactual Credit Assignment from Free Sibling Rollouts for Self-Distilled Agentic Reinforcement Learning” | https://arxiv.org/abs/2606.29476 | 2026.06 | counterfactual token credit | 复用 GRPO sibling rollouts 估计带符号反事实信用，并联动 KL controller 与 token-wise KL polarity |
| S18 | Songjun Tu et al., “UCOB: Learning to Utilize and Evolve Agentic Skills via Credit-Aware On-Policy Bidirectional Self-Distillation” | https://arxiv.org/abs/2606.29502 | 2026.06 | return-routed bidirectional OPSD | 在同任务同 anchor state 比较 skill/no-skill return，局部选择 teacher 方向并共同演化技能记忆 |
| S19 | Jinyang Wu et al., “SEED: Self-Evolving On-Policy Distillation for Agentic Reinforcement Learning” | https://arxiv.org/abs/2607.14777 | 2026.07 | self-evolving skill distillation | 策略从完成轨迹反思并刷新 hindsight skills，再用 gated on-policy self-distillation 内化 |
| S20 | Junlin Liu et al., “From Proprietary to Open-Source: Bridging the Distribution Gap via Multi-Agent Protocol Distillation in Agentic Search” | https://arxiv.org/abs/2607.24280 | 2026.07 | heterogeneous protocol bridge | 把闭源教师探索轨迹压成 style-normalized JSON protocol，作为开源学生同源 teacher branch 的 PI |
| S21 | Xu Xia et al., “From Scoring to Acting: Outcome-Verified Comparative Self-Distillation for LLM Agents” | https://arxiv.org/abs/2607.27937 | 2026.07 | verified teacher continuation | 在失败轨迹 prefix tree 上让 teacher 真正续写，只蒸馏通过环境验证的成功 continuation |
| S22 | Binbin Zheng et al., “Group-Reflective Self-Distillation for Agentic Reinforcement Learning” | https://arxiv.org/abs/2607.28076 | 2026.07 | policy-native group reflection | 对同 prompt 的成败组自反思，生成 DO/AVOID guidance，并用于 turn-specific credit allocation |
| S23 | Chunji Lv et al., “PCSD: Persistent Consistency for Self-Distillation in Agentic Reinforcement Learning” | https://arxiv.org/abs/2608.01837 | 2026.08 | local-persistence calibration | 用自适应窗口、指数衰减与趋势调制识别持续的 teacher support，过滤孤立 noisy gap |
| S24 | Ranxu Zhang et al., “Agentic Reinforcement Learning with Self-Distilled Reward Shaping” | https://arxiv.org/abs/2608.03223 | 2026.08 | native reward shaping | step 内零和 teacher score 经 return-associated TVA gate 后写入原生 reward→advantage 管线 |
| S25 | Yi Yang et al., “Agentic Reinforcement Learning with Observation-Calibrated Self-Distillation” | https://arxiv.org/abs/2608.04788 | 2026.08 | matched-view observation residual | Full/Observation-Ablated replay 做差，去除 scaffold confound，并在高不确定 step 调制 token update |
| S26 | Zi-Han Wang et al., “AgentOPSD: Recursive Self-Distillation for Agentic Reinforcement Learning” | https://arxiv.org/abs/2608.05987 | 2026.08 | recursive turn credit | turn gap 在 log-odds 空间递归更新 success belief，用边际 belief revision 重分配 outcome advantage |
| S27 | Tianjun Pan et al., “Bidirectional Context Self-Distillation for Reinforcement Learning of Skill-Based LLM Agents” | https://arxiv.org/abs/2608.09555 | 2026.08 | complementary skill views | Meta-Skill 增强视图与 Pruned-Skill 精简视图双向校准并重缩放 token advantage |
| S28 | Qizhen Lan et al., “Trust Is Not Enough: Influence Calibration for On-Policy Self-Distillation in Agentic RL” | https://arxiv.org/abs/2608.14945 | 2026.08 | RL-objective utility calibration | 用 teacher-directed perturbation 对 RL surrogate 的一阶影响校准 trust weight，并保持 turn 内辅助质量 |
| S29 | Xiaolong Jin et al., “AHEAD: Adaptive Hindsight with Environment-Augmented Distillation for Agentic RL” | https://arxiv.org/abs/2608.24114 | 2026.08 | step-type-aware PI | routine step 使用环境反馈，错误 step 额外加入 corrective hint，再有界重加权 GRPO |
| S30 | Jingxiao Yang et al., “Reconciling Process Supervision with Outcome-Based Credit in Agentic Policy Optimization” (TASPO) | https://arxiv.org/abs/2608.31077 | 2026.08 | outcome-grounded action credit | 将对齐的成功经验转成 action-level、正、有界、均值保持的 advantage 权重 |

### Latent Space Reasoning 相关（与 OPD 结合的前景）

| # | 论文 | 链接 | 时间 | 核心发现 |
|---|---|---|---|---|
| L1 | Prasad et al., “Effective Reasoning Chains Reduce Intrinsic Dimensionality” | https://arxiv.org/abs/2602.09276 | 2026.02 | 内在维度可作为推理链有效性的量化指标 |
| L2 | Coconut: Training Large Language Models to Reason in a Continuous Latent Space | https://arxiv.org/abs/2412.06769 | ICLR 2025 | 首次 latent space 连续思维 |
| L3 | CODI: Compressing Chain-of-Thought into Continuous Space via Self-Distillation | https://arxiv.org/abs/2502.21074 | EMNLP 2025 | Hidden state 对齐自蒸馏，压缩 CoT |
| L4 | Li et al., “Chain Of Thought Compression: A Theoretical Analysis” | https://arxiv.org/abs/2601.21576 | 2026.01 | 理论证明跳步导致高阶依赖信号指数衰减 |
| L5 | CoLaR / “Think Silently, Think Fast: Dynamic Latent Compression of LLM Reasoning Chains” | https://arxiv.org/abs/2505.16552 | 2025.05 | 动态 latent 压缩推理链 |
| L6 | RuPLaR: Efficient Latent Compression with Rule-Based Priors | https://arxiv.org/abs/2605.09346 | 2026.05 | One-Model One-Step，rule-based prior 引导 latent |
| L7 | SLT: Selective Latent Thinking | https://arxiv.org/abs/2605.25745 | 2026.05 | 选择性压缩，-58.4% chain，仅 -2.8% acc |
| L8 | ATP-Latent: RL for Active Latent Planning | https://arxiv.org/abs/2601.21598 | 2026.01 | Conditional VAE + RL coherence reward |
| L9 | The Illusion of Superposition in Latent Thinking | https://arxiv.org/abs/2604.06374 | 2026.04 | Fine-tuned 模型不支持 superposition |
| L10 | Silenced Visual Latents in MLLMs | https://arxiv.org/abs/2605.02735 | 2026.05 | Visual latents 被 autoregressive shortcut 抑制 |
| L11 | LSTR: Latent Sparse Transcoder Reasoning | https://arxiv.org/abs/2602.01695 | 2026.02 | Sparse transcoders 作为 latent reasoning operators |

### RL 与一般理论

| # | 论文 | 链接 | 说明 |
|---|---|---|---|
| R1 | Levine, “Reinforcement Learning and Control as Probabilistic Inference” | https://arxiv.org/abs/1805.00909 | RL-as-inference 框架的经典教程 |
| R2 | Lightman et al., “Let’s Verify Step by Step” | https://arxiv.org/abs/2305.20050 | ICLR 2024 |
| R3 | Rafailov et al., “Direct Preference Optimization” (DPO) | https://arxiv.org/abs/2305.18290 | NeurIPS 2023 |
| R4 | Shah et al., “A Comedy of Estimators: On KL Regularization in RL Training of LLMs” | https://arxiv.org/abs/2512.21852 | 2026 |
| R5 | Shenfeld et al., “RL’s Razor: Why Online Reinforcement Learning Forgets Less” | https://arxiv.org/abs/2509.04259 | 2025.09 |

### 六、一句话总结 OPD 的主线，是

从“学生在自己的 rollout 上向外部教师学习”发展为后训练中的通用 dense supervision 框架；OPSD 的出现，把问题推进到“如何把训练期特权信息、反馈、hint 与反思变成可信的自教师信号”。

Agentic OPSD 又增加了环境状态转移与长时程信用分配：outcome verifier 决定更新方向，privileged signal 决定轨迹内部哪里多学、哪里少学，step/turn/action 粒度决定监督能否对齐真实决策。常规 OPD 继续解决 strong-to-weak、多教师、长序列与 token-level 稳定性；Agentic OPSD 则围绕 teacher utility、局部信用、技能演化和异构协议展开。latent OPD / latent OPSD 的机会，是在 hidden state、latent step 或 tool-state transition 层面承接这些可验证、可过滤的 teacher signal。
编辑于 2026-09-09 14:37・上海pmp到底是什么？一、PMP是什么PMP®(Project Management Professional)是项目管理领域的高级认证，它被PMI®在全球200多个国家和地区广泛推广，被视为项目管理领域内最具含金量...一、PMP是什么PMP®(Project Management Professional)是项目管理领域的高级认证，它被PMI®在全球200多个国家和地区广泛推广，被视为项目管理领域内最具含金量...

![](../images/8095c3b5bd70a250f0ecc832962awebp.jpg)

长弓张100+热议​赞同 354​​21 条评论​643 ​28 ​分享​申请转载​​