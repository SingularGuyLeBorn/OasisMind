---
title: "改写版 · 为什么有了 Reward，我们还是不断把 Teacher 请回来"
source: https://zhuanlan.zhihu.com/p/2091145869794068287
author: 万理的探求者（原文）· 改写版
---
# 为什么有了 Reward，我们还是不断把 Teacher 请回来

在强化学习的历史里，有一个很有意思的循环。

最开始，我们教模型：专家怎么做，你就怎么做——这是模仿学习。后来人们觉得这样太弱了, 真正的智能体不该只会模仿，而应该自己探索、根据最终结果学习。于是有了强化学习：只告诉 Agent 最后成功还是失败，剩下的让它自己学。

但几十年之后，到了大模型后训练，尤其是 Agentic RL，我们又开始频繁地把 Teacher 请回来：SFT、Demonstration、Knowledge Distillation、GKD、On-Policy Distillation、OPSD，以及各种 Teacher-guided RL。

于是问题出现了：**既然已经有 Reward，为什么还需要 Teacher？** 反过来，如果 Teacher 能告诉模型每个 Token 该怎么走，为什么又还需要 Reward？

一句话：**Reward 直接对应任务目标，Teacher 给出行为方向。** 从 Behavior Cloning、[DAgger](https://proceedings.mlr.press/v15/ross11a.html)、RLHF 到今天的 [On-Policy Distillation](https://thinkingmachines.ai/blog/on-policy-distillation/)，这段历史一直在寻找它们最好的组合方式。

这里要区分一个容易混淆的点：Reward 也可以是过程奖励（比如每一步验证器给的反馈），并不只出现在终点。但过程奖励来自环境或验证器对「这一步做没做对」的判定，Teacher 给出的是分布：这个行为在它看来能打多少分，以及同一状态下其他可选动作分别占多少分。前者的信号是「对错」，后者不仅告诉你当前动作好不好，还告诉你其他动作哪些也是坏的, 哪些是好的。当过程奖励本身由奖励模型给出时，这个奖励模型其实已经在扮演一种 Teacher 的角色——现代系统里，Reward 和 Teacher 的边界往往就在这里。

所以更准确的表述是：**Reward 评判的是当前行为的对错，Teacher 给出的是这个行为的分值，以及同一状态下其他动作各占多少分——也就是分布。**

## 1. Behavior Cloning：最直观的学习信号

假设有一个专家策略 $\pi_E(a|s)$，它决定在状态 $s$ 下采取动作 $a$。收集很多专家轨迹 $D_E=\{(s_1,a_1),(s_2,a_2),\dots\}$，最简单的做法就是：专家在 $s$ 下做了 $a$，我也学着在 $s$ 下做 $a$。这就是 Behavior Cloning，目标函数为

$$
\mathcal L_{\text{BC}}=-\mathbb E_{(s,a)\sim D_E}[\log\pi_\theta(a|s)].

$$

如果动作是文本里的 Token（记为 $y_t$），它就是我们熟悉的 SFT 目标：$\mathcal L_{\text{SFT}}=-\sum_t\log\pi_\theta(y_t|x,y_{<t})$。**LLM 的 SFT，本质上就是大规模的 Behavior Cloning。**

这种学习信号太清楚了。比如专家告诉你：当前代码运行失败、报 ImportError，正确动作是先检查 package 是否安装。模型不需要自己探索十条路线，它直接拿到 $(s,a^*)$，于是 $\pi_\theta(a^*|s)$ 提高。每个状态都有明确的局部目标，相比「任务最后只给 Success=0」，Teacher 的信息量高得多。这就是模仿学习的巨大优点：**稠密监督**。

## 2. Distribution Shift：模仿学习的致命问题

训练时，模型看到的状态来自专家：$s\sim d_{\pi_E}$（$d_{\pi_E}$ 是专家实际访问的状态分布）。但部署时，模型看到的状态来自自己：$s\sim d_{\pi_\theta}$。而通常 $d_{\pi_E}\neq d_{\pi_\theta}$。

举个直观的例子。专家轨迹是 A → B → C → D → Success，Behavior Cloning 照着学。但部署时模型在 B 犯了个小错误，走到了 X。训练数据里根本没有「X 之后怎么办」，因为专家从不会跑到 X。模型只能乱猜：X → Y → Z，越来越陌生。一个小错误被不断放大，这就是经典的 **Compounding Error（误差累积）**。

短序列里这个问题还不明显。假设任务只有 3 步，每步正确率 0.99，整条轨迹成功率约 $0.99^3\approx0.97$，还不错。但如果任务有 500 步：$0.99^{500}\approx0.0066$，即使每步 99% 正确，整轨成功率也接近 0。**长程 Agent 会极大地放大这个问题：你不能只教模型在专家走过的路上怎么走，因为模型真正需要学的是「自己走偏以后怎么办」。**

## 3. DAgger：让 Teacher 到学生的状态上来教

DAgger 的核心思想可以用一句话概括：**不要只在专家的状态分布上向专家学习，应该让 Learner 自己跑，然后在它真正访问的状态上去问专家。**

流程变成：Learner rollout → 进入自己的状态 → 问 Expert「这里你会怎么做」→ 把正确动作加入训练数据 → 继续训练。

普通 Behavior Cloning 里，Teacher 在专家熟悉的状态上教学生；DAgger 里，Teacher 在学生真正会遇到的状态上教学生。也就是把教学地点从 Expert-policy states 挪到 Learner-policy states。

这个思想非常重要。二十多年以后，它会以一种非常熟悉的形式重新出现在 On-Policy Distillation 里。DAgger 不是 OPD 的直接算法祖先，两者有大量技术差异，但它们共享同一个结构性思想：**不要只给学生一份离线的专家答案，让学生先进入自己会遇到的状态，然后在那里请教师教它。**

## 4. RL 的代价：稀疏奖励与信用分配

那为什么不干脆不要 Teacher，直接做 RL？假设整条轨迹 $\tau=(s_0,a_0,s_1,a_1,\dots,s_T)$ 最终获得奖励 $R(\tau)$，我们真正想优化的是

$$
J(\theta)=\mathbb E_{\tau\sim\pi_\theta}[R(\tau)],

$$

策略梯度可以粗略写成 $\nabla_\theta J=\mathbb E[\sum_t A_t\nabla_\theta\log\pi_\theta(a_t|s_t)]$。其中 $A_t$ 告诉模型这个动作比预期好多少：$A_t>0$ 提高概率，$A_t<0$ 降低概率。

这意味着 Agent 可以发现专家自己也没想到的策略，甚至 $\pi_\theta>\pi_E$——学生可以超过教师。这是 RL 相比纯模仿学习最重要的吸引力。

但代价是：**学习信号突然变得非常稀疏。** 考虑一个 Coding Agent 执行了 300 步，最后 Tests failed、Reward=0。这个 Reward 只告诉模型「整体不对」，却没说哪里不对。真正的错误可能发生在第 27 步的一次错误架构判断，后面 273 步只是不断放大它。那该惩罚 $a_{27}$、$a_{103}$ 还是 $a_{296}$？这就是 **Credit Assignment（信用分配）** 问题。

所以 Reward 有一个很奇怪的性质：它直接对应最终目标，但信息密度很低——一个 0 可能总结了 300 步复杂轨迹。Teacher 却可以在每一步告诉你：这里应该 grep、这里不要继续修改、这里应该先运行 tests。**Reward 是低带宽但目标对齐，Teacher 是高带宽但可能有偏。** 这是理解 RL 与蒸馏关系最重要的一组矛盾。

## 5. 把 Teacher 请回来：RLHF 与蒸馏

Pure RL 最大的问题不只是「难」，而是浪费信息。假设 Teacher 已经知道「这一步最好先检查 tests」，Pure RL 会怎么学？学生可能要把方案 A、B、C 都失败一遍才试到 D，然后通过 Reward 慢慢推断 D 比较好。但 Teacher 本来可以直接告诉你 D。**如果我们已经拥有一个更强的模型，为什么非要逼学生从零探索 Teacher 已经知道的东西？** 这就是 Teacher 第一次重新被请回来。

而且 RLHF 从一开始就不是纯 RL。经典 Pipeline 通常先有 SFT——先模仿高质量 Demonstration，本质就是 Behavior Cloning——然后才进入 Reward 优化。RL 阶段还经常存在 Reference Policy $\pi_{\text{ref}}$，用 $D_{\mathrm{KL}}(\pi_\theta\|\pi_{\text{ref}})$ 约束策略不要跑得太远。所以现代 LLM 后训练从来没有真正彻底抛弃 Imitation。

Knowledge Distillation 又带来了更强的 Teacher 信号。普通 SFT 里，Teacher 只告诉你正确 Token 是哪个（$y=A$）；而一个完整 Teacher Model 可以告诉你整个分布 $q(a|s)$：A: 0.60、B: 0.25、C: 0.10、D: 0.05。这比「正确答案=A」信息量大得多——**Learn from distributions, not only labels**。

于是一类方法（GKD 等）直接优化两个分布之间的 divergence。比如 Forward KL：$D_{\mathrm{KL}}(q\|\pi_\theta)=\sum_a q(a|s)\log\frac{q(a|s)}{\pi_\theta(a|s)}$。因为 $q$ 是固定的 Teacher，对学生来说其梯度等价于最小化 $-\sum_a q(a|s)\log\pi_\theta(a|s)$，也就是 Teacher-weighted Cross Entropy。它使用整个 vocabulary distribution，在同一个 state 上告诉你很多动作的相对偏好，是一种**低方差、稠密的分布级信号**。

## 6. On-Policy Distillation：学生自己走，教师在那里教

但传统蒸馏又重新遇到了 Behavior Cloning 的老问题。假设 Teacher rollout 出轨迹 $\tau_T$，学生只在 Teacher trajectory 上学习（$s\sim d_q$）。可学生真正 rollout 时访问的是 $s\sim d_{\pi_\theta}$，而 $d_q\neq d_{\pi_\theta}$。Distribution Shift 又回来了。

于是非常自然的想法再次出现：不要只让 Teacher 在自己的轨迹上教，让学生自己 rollout。**这就是 OPD 最核心的结构**：学生 $\pi_\theta$ 先自己和环境交互（$s_t\sim d_{\pi_\theta}$），然后在学生真正遇到的 $s_t$ 上调用 Teacher $q(\cdot|s_t)$，让教师在学生真实的历史上给反馈。

这不是 DAgger 的简单重复，而是 DAgger 思想在大模型蒸馏上的当代形式。它同时保留了两种东西：RL 的 on-policy 状态覆盖（学生在自己会遇到的状态上被纠正），和蒸馏的稠密分布信号（教师在每个前缀上给出方向）。

## 7. OPD 内部的两条路线

学生 rollout 到 $s_t$，Teacher 给出 $q(\cdot|s_t)$，接下来怎么训练学生？大体有两种思路。

**第一种：直接做 Distribution Matching。** 最直接的方法是最小化 $\mathcal L_{KD}=D(q(\cdot|s_t),\pi_\theta(\cdot|s_t))$，比如 $D_{\mathrm{KL}}(q\|\pi_\theta)$ 或其他 divergence。Teacher 给出整个 distribution，Student 直接向它靠近。这是典型的 GKD / Direct Distillation 思想：**Teacher distribution 本身直接进入 Loss。**

**第二种：把 Teacher Signal 变成 Policy Gradient Signal。** 这条路线不直接最小化完整 KL，而是在学生自己 sample 出来的动作 $a_t\sim\pi_\theta(\cdot|s_t)$ 上计算一个 Teacher-derived signal，例如

$$
A_t^{T}\propto\log q(a_t|s_t)-\log\pi_\theta(a_t|s_t).

$$

如果 $q(a_t|s_t)>\pi_\theta(a_t|s_t)$，说明 Teacher 比 Student 更喜欢这个动作，$A_t^T>0$ 应该提高它的概率；反之则降低。然后用类似 Policy Gradient 的形式：

$$
\mathcal L_{OPD-PG}=-\mathbb E\left[\operatorname{sg}(A_t^T)\log\pi_\theta(a_t|s_t)\right],

$$

其中 $\operatorname{sg}$ 表示 Stop Gradient。也就是说，把 Teacher 与 Student 的差异解释成一个类似 Advantage 的学习信号。

GKD 和 PG-OPD 的区别不是「有没有 Teacher」——两者都有 Teacher，也都可以 $s\sim d_{\pi_\theta}$ 做 On-Policy。真正的区别在优化形式：Direct / GKD-style 直接优化 $D(q,\pi_\theta)$，天然可以利用 full distribution information；PG-style OPD 则是在 sampled action 上产生 $A^T(s,a)$，再乘 $\nabla_\theta\log\pi_\theta(a|s)$。**它们使用同一个 Teacher，但把 Teacher 信息注入 Student 优化的方式不同。**

为什么会有人愿意用 PG 风格，而不是全部做 GKD？Direct Distillation 信息量很有吸引力：一次 Teacher Forward 可以提供整个 vocabulary 的信息，而 sample-based PG 往往只真正更新 $a_t$ 附近的 sampled signal，所以 GKD 可以更 dense、方差更低。但 PG 形式有一个重要的工程和算法吸引力：**它和 RL 已经拥有相同的 Policy Gradient 接口。**

## 8. Reward 与 Teacher 进入同一个框架

这时候一件漂亮的事情发生了：Teacher Advantage 和 RL Advantage 可以进入同一个框架。普通 RL：$\mathcal L_{RL}=-\mathbb E[A_t^{R}\log\pi_\theta(a_t|s_t)]$；PG-style OPD：$\mathcal L_{OPD}=-\mathbb E[A_t^{T}\log\pi_\theta(a_t|s_t)]$。如果简单相加 $\mathcal L=\mathcal L_{RL}+\lambda\mathcal L_{OPD}$，那么在最简单的情形下：

$$
\mathcal L=-\mathbb E\left[(A_t^R+\lambda A_t^T)\log\pi_\theta(a_t|s_t)\right],

$$

于是可以定义 $A_t^{total}=A_t^R+\lambda A_t^T$。这就是一个非常自然的解释：**Reward 给一个 Advantage，Teacher 再给一个 Advantage，最后两种学习信号共同推动 Policy。**

但「Loss 相加」和「Reward 相加」并不是一回事。我们可以写 $\mathcal L=\mathcal L_{RL}+\lambda\mathcal L_{OPD}$，如果两项恰好都是 Policy Gradient 形式，数学上可能整理成 $A^R+\lambda A^T$ 共同加权 $\log\pi$。但这并不意味着必须把 Teacher Signal 塞进 Environment Reward，例如 $r_t'=r_t^{env}+\lambda r_t^T$，然后再重新算 Return、算 GAE、训练 Critic——这是另外一个层次的问题。所以至少要区分：**Objective-level combination** 与 **Environment reward shaping**，它们不是同一个概念。

## 9. 为什么有 Reward 以后还需要 Teacher

到这里终于可以回答最核心的问题。因为 Reward 只告诉你：终点好不好。Teacher 可以告诉你：从这里往哪个方向更像一条好路。

假设一个任务有 1000 个可能动作序列，Reward 可能只告诉你：trajectory 1: 0、trajectory 2: 0、…… trajectory 927: 1。Teacher 则可能直接告诉你：State 1 上 A 比 B 好，State 2 上 C 明显不合理，State 3 应该优先 Search，State 4 这个 Token 概率太高了。也就是说：**Teacher drastically reduces the search space（教师大幅缩小搜索空间）。**

那反过来：既然 Teacher 信息这么丰富，为什么还需要 Reward？这个问题更有意思。

假设我们只优化 $D(q,\pi_\theta)$，最终会发生什么？理想情况下 $\pi_\theta\rightarrow q$，也就是说 Student 越来越像 Teacher。问题是：$q$ 并不一定等于 $\pi^*$。Teacher 可能自己就会犯错、某些任务上能力不足、风格与真实 Reward 不完全一致、对某些 state 判断错误、不是任务真正的最优策略。所以：**Teacher is guidance, not ground truth（教师是引导，不是真值）。**

Teacher 最大的危险是：它可能给 Student 设一个天花板。如果目标只有 $\pi_\theta\rightarrow q$，那么最完美的 Student 就是 $\pi_\theta=q$。这意味着：Teacher 做不到的事情，Student 也没有动力去超过。但 RL 的目标是 $\max_\theta\mathbb E_{\tau\sim\pi_\theta}[R(\tau)]$，只要 Student 找到了一个 $R(\tau)>R(\tau_T)$ 的策略，RL 就会奖励它。所以 Reward 保留了一个非常重要的东西：**Possibility of surpassing the Teacher（超越教师的可能性）。**

## 10. Bias–Variance 的权衡

于是整个问题变成了 Bias–Variance / Direction–Objective 的权衡：

**Teacher Signal** 的优点是 Dense、Low variance、Exploration efficient；缺点是 Potentially biased——因为 Teacher 不一定最优。

**Reward Signal** 的优点是 Directly aligned with task objective、Can surpass Teacher；缺点是 Sparse、High variance、Credit assignment difficult。

于是现代 Post-Training 越来越像是在解决：**如何用 Teacher 降低方差和探索成本，同时用 Reward 防止 Teacher 把 Policy 锁死。**

所以「纯 RL vs 纯 Distillation」很可能本来就是一个错误问题。这和我们前几篇技术思想史里看到的模式非常相似：人们喜欢问 Long Context 还是 Memory，最后发现 Long Context + Memory 更合理；人们问 Planning 还是 Reactive Policy，最后发现 Planning + Reactive Control 更合理。现在又问 RL 还是 Distillation，很可能答案同样是：**Reward + Teacher**。只是两种信号应该在什么时候、以什么比例、以什么形式组合，仍然是一个开放问题。

## 11. 学习什么时候应该相信 Teacher

真正聪明的系统甚至不应该永远同样相信 Teacher。假设训练早期 Student 很弱，Teacher $q$ 远强于 Student $\pi_\theta$，那么此时 Teacher Signal 极其有价值，可以 $\lambda_T\gg0$ 强烈依赖 Teacher。但随着 Student 变强：$\pi_\theta\rightarrow q$，Teacher 提供的新信息越来越少，甚至某些状态上 $\pi_\theta$ 可能已经超过 Teacher。这时继续强迫 $\pi_\theta\rightarrow q$ 反而可能伤害学习。

所以一个非常自然的未来方向是：

$$
\lambda_T=f(\text{Student competence, Teacher confidence, task reward, state}).

$$

也就是说：**不是永远相信 Teacher，而是学习什么时候应该相信 Teacher。**

这其实又变成了一个 Meta-Control 问题。Planning 那篇文章最后问：什么时候值得 Planning？Memory 那篇文章最后问：什么信息值得保存？这里的问题则变成：什么时候值得听 Teacher？于是 Student 在一个 state 上可能需要判断：Teacher 很确定而且比我强→多听 Teacher；Teacher 与 Reward 冲突→更相信 Reward；Teacher 自己不确定→少蒸馏；我已经比 Teacher 强→逐渐退休 Teacher。这时候 Distillation 本身也不再是一个固定 Loss，它开始成为一种可以选择的控制信号。

## 12. 这段历史真正的 Punchline

最开始，我们认为学习是复制专家的行为；后来我们认为学习应该是不要问专家、自己根据结果探索；再后来我们发现：如果已经有人知道答案，完全从零探索是一种巨大的浪费。但我们同时又知道：如果永远只听专家，就永远受限于专家。

所以真正成熟的学习系统可能不会选择 Imitation or RL，而是选择 **Imitation for guidance + RL for autonomy**。用一句更直观的话：**Teacher 告诉你「别人会怎么做」，Reward 告诉你「这样做到底好不好」。**

这也是为什么有了 Reward 以后，我们还是要把 Teacher 请回来。
