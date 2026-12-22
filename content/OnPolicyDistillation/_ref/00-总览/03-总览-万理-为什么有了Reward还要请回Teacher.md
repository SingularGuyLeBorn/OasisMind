---
title: "总览 · 万理：为什么有了 Reward，我们还是不断把 Teacher 请回来"
source: https://zhuanlan.zhihu.com/p/2091145869794068287
author: 万理的探求者
---
**为什么有了 Reward，我们还是不断把 Teacher 请回来？——从模仿学习、RLHF 到 On-Policy Distillation在强化学习的历史里，有一个非常有意思的循环。**

最开始，我们教模型： 专家怎么做，你就怎么做。 这就是 Imitation Learning。 后来人们觉得这样太弱了。 真正的智能体不应该只会模仿别人，而应该自己探索，根据最终结果学习。 于是我们有了：

$$
Reinforcement Learning

$$

它的理想非常诱人： 不需要告诉 Agent 每一步应该做什么。 只需要告诉它： 最后成功了还是失败了。 如果任务成功：

$$
R(\tau)=1

$$

失败：

$$
R(\tau)=0

$$

剩下的让 Agent 自己学。 听起来，这似乎比模仿学习高级得多。 但是几十年之后，一个非常奇怪的事情发生了。 到了今天的大模型后训练，尤其是 Agentic RL，我们又开始越来越频繁地把 Teacher 请回来。 SFT。 Demonstration。 Knowledge Distillation。 GKD。 On-Policy Distillation。 OPSD。 各种 Teacher-guided RL。 于是一个非常自然的问题出现：

既然我们已经有 Reward 了，为什么还需要 Teacher？ 更进一步： 如果 Teacher 可以告诉模型每一个 Token 应该怎么走，为什么又还需要 Reward？ 这其实是整个现代 LLM Post-Training 里一个非常核心的矛盾。 如果把它压缩成一句话：

$$
Reward 直接对应任务目标，Teacher 给出行为方向。

$$

两种信号解决的根本不是同一个问题。 而从 Behavior Cloning、DAgger、RLHF 一直到今天的 On-Policy Distillation，几十年的历史，本质上一直在寻找：

$$
Direction + Objective

$$

之间最好的组合方式。

**符号约定**：$\pi_E$ 是专家策略（expert policy），$\pi_	heta$ 是学生策略（student policy）；$s$ 是状态，$a$ 是动作，$a^*$ 是专家给出的正确动作；$y_t$ 是生成文本里的第 $t$ 个 token，$	au$ 是完整轨迹（一串状态与动作），$R(	au)$ 是轨迹奖励；$D_E$ 是专家轨迹数据集，$d_{\pi_E}$ 与 $d_{\pi_	heta}$ 分别是专家与学生实际访问到的状态分布。BC 是 Behavior Cloning（行为克隆），SFT 是监督微调，KD 是知识蒸馏，OPD 是 On-Policy Distillation（在线策略蒸馏），KL 是 KL 散度。

## 1. Behavior Cloning：最直观的学习信号

$$
\pi_E(a|s)

$$

然后收集很多专家轨迹：

$$
D_E= \{ (s_1,a_1), (s_2,a_2), \dots \}

$$

最简单的做法就是： 专家在状态 $s$ 下做了 $a$，那我也学习在 $s$ 下做 $a$。 于是得到 Behavior Cloning。 它的目标函数和今天的 SFT 非常像：

$$
\mathcal L_{BC} = - \mathbb E_{(s,a)\sim D_E} [ \log \pi_\theta(a|s) ]

$$

如果动作是语言 Token： $a_t=y_t$ 那么就是我们今天极其熟悉的：

$$
\mathcal L_{SFT} = - \sum_t \log \pi_\theta(y_t|x,y_{<t})

$$

也就是说： LLM 的 SFT，本质上就是大规模 Behavior Cloning。

**Behavior Cloning 为什么如此诱人？因为它的学习信号太清楚了。**

假设专家告诉你： 当前状态： 代码运行失败，报 ImportError。 专家动作： 先检查 package 是否安装。 模型不需要自己探索十条路线。 它直接获得： $(s,a^*)$ 于是：

$$
\pi_\theta(a^*|s)\uparrow

$$

每一个状态都有一个非常明确的局部学习目标。 相比一个任务最终只给： Success = 0 Teacher 的信息量显然高得多。 因此 Imitation Learning 有一个巨大的优点：

$$
Dense Supervision

$$

## 2. Distribution Shift：模仿学习的致命问题

$$
Distribution Shift

$$

训练的时候，模型看到的状态来自专家：

$$
s\sim d_{\pi_E}

$$

因为数据是专家产生的。 但真正部署时，模型看到的状态来自自己：

$$
s\sim d_{\pi_\theta}

$$

而通常：

$$
d_{\pi_E} \neq d_{\pi_\theta}

$$

这件事情看起来很抽象，但其实非常直观。

**只要自己犯一个小错误，模型就可能进入专家从没去过的世界假设专家轨迹是：**

A → B → C → D → Success Behavior Cloning 学习： A → B B → C C → D 但是部署的时候，模型在 B 犯了一个小错误： A → B → X 问题来了。 训练数据里根本没有： X → ? 因为专家从来不会跑到 X。 于是模型只能乱猜： X → Y → Z → 更陌生的状态一个小错误开始不断放大。 这就是经典的：

$$
Compounding Error

$$

**短序列里这个问题还不明显，长程 Agent 里会极其严重如果任务只有：**

$3$ 步， 每一步正确率： $0.99$ 那么整条轨迹成功概率大约：

$$
0.99^3\approx0.97

$$

还不错。 但如果任务有： $500$ 步：

$$
0.99^{500}\approx0.0066

$$

即使每一步都有 99% 的正确率， 完整轨迹成功率也可能接近： $0$ 所以长时程 Agent 会极其放大 Behavior Cloning 的一个根本问题： 你不能只教模型在专家走过的路上应该怎么走。 因为模型真正需要学的是： 当它自己已经走偏以后，应该怎么办。

## 3. DAgger：让 Teacher 到学生的状态上来教

学生

不要只在专家的状态分布上向专家学习。 应该让 Learner 自己跑。 即：

$$
s\sim d_{\pi_\theta}

$$

然后在 Learner 真正访问到的状态上，去问 Expert： 在这里，你会怎么做？ 流程大概变成： Learner rollout → 进入自己的状态 → Ask Expert → Expert 给正确动作 → 加入训练数据 → 继续训练 Learner 这是一个非常重要的变化。

**DAgger 真正改变的不是 Loss，而是“Teacher 在哪里教”普通 Behavior Cloning：**

$$
s\sim d_{\pi_E}

$$

Teacher 在： Expert 自己熟悉的状态上教 Student。 DAgger：

$$
s\sim d_{\pi_\theta}

$$

Teacher 在： Student 自己真正会遇到的状态上教 Student。 也就是说：

$$
Expert-policy states \rightarrow Learner-policy states

$$

这个思想非常重要。 因为二十多年以后，它会以一种非常熟悉的形式重新出现在：

$$
On-Policy Distillation

$$

里。 DAgger 并不是今天 OPD 的直接算法祖先，两者当然有大量技术差异。 但是它们共享了一个非常深的结构性思想： 不要只给 Student 一份离线的专家答案。 让 Student 自己进入它会遇到的状态，然后在那里请 Teacher 教它。

## 4. RL 的代价：稀疏奖励与信用分配

用

如果真正关心的是： 最后任务有没有完成， 为什么一定需要 Expert 告诉你每一步怎么走？ 假设整条 Agent trajectory：

$$
\tau= (s_0,a_0,s_1,a_1,\dots,s_T)

$$

最终获得：

$$
R(\tau)

$$

我们真正想优化的其实是：

$$
J(\theta) = \mathbb E_{\tau\sim\pi_\theta} [ R(\tau) ]

$$

这就是 RL。 Policy Gradient 可以粗略写成：

$$
\nabla_\theta J = \mathbb E \left[ \sum_t A_t \nabla_\theta \log\pi_\theta(a_t|s_t) \right]

$$

其中： $A_t$ 告诉模型： 这个动作相对于预期来说，到底有多好。 于是： $A_t>0$ 提高这个动作概率。 $A_t<0$ 降低这个动作概率。

**RL 看起来终于摆脱 Teacher 了这时整个学习范式发生了巨大变化。**

Imitation Learning 是： 告诉模型应该怎么做。 RL 是： 只告诉模型这样做最后好不好。 也就是：

$$
Action Supervision \rightarrow Outcome Supervision

$$

这意味着 Agent 可以发现： Expert 自己也没想过的策略。 甚至理论上：

$$
\pi_\theta > \pi_E

$$

也就是： Student 可以超过 Teacher。 这是 RL 相比纯模仿学习极其重要的吸引力。

**但这次我们付出了一个巨大的代价：学习信号突然变得非常稀疏考虑一个 Coding Agent。**

它执行了： $300$ 步。 最后： Tests failed. Reward = 0 这个 Reward 告诉模型： 整体不对。 但没有告诉它： 到底哪里不对。 真正错误可能发生在： $t=27$ 当时 Agent 做了一个错误的架构判断。 后面： $273$ 步只是不断放大这个错误。 最终 Reward： $R=0$ 但究竟应该惩罚： $a_{27}$ 还是： $a_{103}$ 还是： $a_{296}$ ？ 这就是：

$$
Credit Assignment

$$

问题。

**所以 Reward 有一个非常奇怪的性质Reward 的优点是：**

$$
它直接对应最终目标

$$

如果 Benchmark 真正关心： Tests passed? 那这个 Reward 非常干净。 但是 Reward 的缺点是：

$$
Information Density 很低

$$

一个： 0 可能总结了 300 步复杂轨迹。 Teacher 却可以在每一步告诉你： 这里应该 grep。 这里不要继续修改。 这里应该先运行 tests。 这里这个 token 不合理。 所以 Teacher 和 Reward 的信息结构完全不同。 可以把它们非常粗略地概括成：

$$
Reward： 低带宽， 但目标对齐

$$

和：

$$
Teacher： 高带宽， 但可能有偏

$$

我认为这是理解 RL 与 Distillation 关系最重要的一组矛盾。

## 5. 把 Teacher 请回来：RLHF 与蒸馏Pure RL 最大的问题，不只是“难”，

而是浪费信息假设 Teacher 已经知道：

这一步最好先检查 tests。 Pure RL 会怎么学？ Student 可能要： 尝试方案 A → 失败尝试方案 B → 失败尝试方案 C → 失败尝试方案 D → 成功然后通过 Reward 慢慢推断： D 比较好。 但 Teacher 本来可以直接告诉你： D。 所以一个非常自然的问题重新出现： 如果我们已经拥有一个更强的模型，为什么非要逼 Student 从零探索 Teacher 已经知道的东西？ 这就是 Teacher 第一次重新被请回来。

**这并不是 RL 的失败，而是 Exploration 的成本RL 一个最强的地方是：**

$$
可以自己发现新策略

$$

但“自己发现”的另一面就是：

$$
必须探索

$$

而探索不是免费的。 特别是在 Agent 任务里，一条 trajectory 可能需要： 数十个 Tool Call； Browser； Shell； Code Execution； Environment Interaction； 几分钟甚至更久。 如果大量 rollout 最终只是为了重新发现 Teacher 已经知道的行为， 训练效率会非常低。 于是出现一个非常自然的思想：

$$
让 Reward 决定终点， 让 Teacher 帮你减少无意义探索。

$$

**其实 RLHF 从一开始就不是“纯 RL”今天大家很容易把 RLHF 理解成：**

用 RL 训练 LLM。 但经典 RLHF Pipeline 本身就是一个非常明显的混合系统。 通常先有：

$$
SFT

$$

也就是： 先模仿高质量 Demonstration。 然后才进入 Reward 优化。 例如经典结构： Pretraining → SFT → Reward Model → PPO / RL 这里：

$$
SFT

$$

本质上就是 Behavior Cloning。 所以 RLHF 的起点从来就不是： 一个随机 Policy 自己探索语言世界。 而是： 先给它一个非常强的 imitation prior。

**而且 RL 阶段通常还不让 Policy 跑得太远经典 RLHF 中经常还会存在一个 Reference Policy：**

$$
\pi_{ref}

$$

并加入类似：

$$
D_{\mathrm{KL}} ( \pi_\theta \| \pi_{ref} )

$$

的约束。 于是优化目标可以粗略理解成：

$$
\max_\theta \mathbb E[R] - \beta D_{\mathrm{KL}} ( \pi_\theta \| \pi_{ref} )

$$

什么意思？ 就是： 你可以为了 Reward 改变 Policy。 但不要一下子跑得离原来的好模型太远。 这其实再次体现了一个非常典型的结构：

$$
Reward Optimization + Behavior Prior

$$

所以现代 LLM Post-Training 从来都没有真正彻底抛弃 Imitation。

**Knowledge Distillation 又带来了一个更强的 Teacher Signal普通 SFT 里，Teacher 通常只告诉你：**

正确 Token 是哪个。 比如： A 你只知道： $y=A$ 但是一个完整 Teacher Model 可以告诉你： $q(a|s)$ 例如： A : 0.60 B : 0.25 C : 0.10 D : 0.05 这比： 正确答案 = A 信息量大得多。 因为 Teacher 不只告诉你： 谁第一。 还告诉你： A 比 B 好多少，B 又比 C 好多少。 这就是经典 Knowledge Distillation 很重要的一个思想：

$$
Learn from distributions, not only labels

$$

**于是 GKD 这一类方法提供了更加 Dense 的学习信号假设 Teacher：**

$$
q(\cdot|s)

$$

Student：

$$
\pi_\theta(\cdot|s)

$$

一种非常自然的方式就是直接优化二者之间的 divergence。 例如 Forward KL：

$$
D_{\mathrm{KL}} ( q\|\pi_\theta ) = \sum_a q(a|s) \log \frac{q(a|s)} {\pi_\theta(a|s)}

$$

因为： $q$ 是固定 Teacher， 对 Student 来说，其梯度等价于最小化：

$$
- \sum_a q(a|s) \log \pi_\theta(a|s)

$$

这就是：

$$
Teacher-weighted Cross Entropy

$$

它可以使用整个 vocabulary distribution。 于是相比只看一个 sampled action： $a_t$ Teacher distribution 可以在同一个 state 上告诉你很多 action 的相对偏好。 这就是 Direct Distillation / GKD 风格方法最吸引人的地方之一：

$$
Low-variance, dense distribution-level signal

$$

## 6. On-Policy Distillation：学生自己走，教师在那里教

教师但传统 Distillation 又重新遇到了 Behavior Cloning 的老问题假设 Teacher rollout：

$$
\tau_T

$$

然后 Student 只在 Teacher trajectory 上学习：

$$
s\sim d_q

$$

那么 Student 真正 rollout 时仍然可能访问：

$$
s\sim d_{\pi_\theta}

$$

而：

$$
d_q\neq d_{\pi_\theta}

$$

熟悉吗？ 这就是几十年前 Behavior Cloning 的问题。 Distribution Shift 又回来了。 所以一个非常自然的想法再次出现： 不要只让 Teacher 在自己的轨迹上教。 让 Student 自己 rollout。

**On-Policy Distillation：让 Student 自己走，再让 Teacher 在那里教这就是 OPD 最核心的结构。**

Student：

$$
\pi_\theta

$$

先自己和环境交互：

$$
s_t\sim d_{\pi_\theta}

$$

然后在 Student 真正遇到的： $s_t$ 上调用 Teacher：

$$
q(\cdot|s_t)

$$

于是流程变成： Student rollout → Student 到达自己的 state → Teacher evaluates this state → 提供 distribution / signal → Update Student 这个结构和普通 Offline Distillation 有一个根本不同：

$$
Teacher 不再只教自己的轨迹， 而是教 Student 自己的轨迹。

$$

**这就是为什么 DAgger 和 OPD 有一个非常漂亮的历史呼应DAgger：**

$$
s\sim d_{\pi_\theta}

$$

然后问 Expert： 在这个 state 你会做什么？ OPD：

$$
s\sim d_{\pi_\theta}

$$

然后问 Teacher： 在这个 state 你的 action/token distribution 是什么？ 两者当然不是一个算法。 但是它们共享同一个结构性洞见：

$$
Train on the learner's own state distribution

$$

而不是永远假设：

$$
d_{teacher} = d_{student}

$$

所以从技术思想史来看，可以画成： Behavior Cloning → 发现 Distribution Shift → DAgger → “在 Learner 自己的 states 上问 Expert” 几十年后： Offline Distillation → 发现 Student rollout states 不同 → On-Policy Distillation → “在 Student 自己的 states 上问 Teacher” 这种历史呼应非常漂亮。

**但是 On-Policy Distillation 内部还有两条完全不同的路线这里需要区分一个经常被混在一起的问题。**

假设 Student rollout 到： $s_t$ Teacher 给出：

$$
q(\cdot|s_t)

$$

接下来到底怎么训练 Student？ 大体可以有两种思路。

**第一种：直接做 Distribution Matching最直接的方法：**

$$
\mathcal L_{KD} = D ( q(\cdot|s_t), \pi_\theta(\cdot|s_t) )

$$

比如：

$$
D_{\mathrm{KL}}(q\|\pi_\theta)

$$

或者其他 divergence。 Teacher 给出整个 distribution， Student 直接向 Teacher distribution 靠近。 这就是非常典型的：

$$
GKD / Direct Distillation

$$

思想。 它的特点是： Teacher distribution 本身直接进入 Loss。

**第二种：把 Teacher Signal 变成 Policy Gradient Signal另一条路线不直接最小化完整 KL。**

而是在 Student 自己 sample 出来的动作：

$$
a_t\sim\pi_\theta(\cdot|s_t)

$$

上计算一个 Teacher-derived signal。 例如一个很自然的量：

$$
A_t^{T} \propto \log q(a_t|s_t) - \log\pi_\theta(a_t|s_t)

$$

直觉上： 如果：

$$
q(a_t|s_t) > \pi_\theta(a_t|s_t)

$$

说明 Teacher 比 Student 更喜欢这个动作。 那么： $A_t^T>0$ 应该增加：

$$
\pi_\theta(a_t|s_t)

$$

反过来： 如果 Teacher 比 Student 更不喜欢这个动作： $A_t^T<0$ 应该降低它的概率。 然后用类似 Policy Gradient 的形式：

$$
\mathcal L_{OPD-PG} = - \mathbb E \left[ \operatorname{sg}(A_t^T) \log \pi_\theta(a_t|s_t) \right]

$$

这里：

$$
\operatorname{sg}

$$

表示 Stop Gradient。 也就是说： 把 Teacher 与 Student 的差异解释成一个“类似 Advantage 的学习信号”。 这就是：

$$
PG-style On-Policy Distillation

$$

**GKD 和 PG-OPD 的区别，不是“有没有 Teacher”两者都有 Teacher。**

也都可以：

$$
s\sim d_{\pi_\theta}

$$

做 On-Policy。 真正的区别在优化形式。

**Direct / GKD-styleTeacher 给：**

$$
q(\cdot|s)

$$

直接优化：

$$
D(q,\pi_\theta)

$$

它天然可以利用：

$$
full distribution information

$$

**PG-style OPDStudent sample：**

$$
a\sim\pi_\theta

$$

Teacher 在 sampled action 上产生： $A^T(s,a)$ 然后：

$$
A^T \nabla_\theta\log\pi_\theta(a|s)

$$

也就是：

$$
Teacher-derived Policy Gradient

$$

所以不能简单地说： GKD 是 Distillation，PG-OPD 是 RL，所以完全没有关系。 更准确的说法是： 它们使用同一个 Teacher，但把 Teacher 信息注入 Student 优化的方式不同。

**为什么会有人愿意用 PG 风格，而不是全部做 GKD？如果只看信息量，**

Direct Distillation 很有吸引力。 因为一次 Teacher Forward：

$$
q(\cdot|s)

$$

可以提供整个 vocabulary 的信息。 而 sample-based PG 往往只真正更新： $a_t$ 附近的 sampled signal。 所以直觉上：

$$
GKD 可以更 dense、方差更低

$$

这是一个非常真实的优势。 但 PG 形式也有一个非常重要的工程和算法吸引力： 它和 RL 已经拥有相同的 Policy Gradient 接口。

**这时候一个非常漂亮的事情发生了：Teacher Advantage 和 RL Advantage 可以进入同一个框架普通 RL：**

$$
\mathcal L_{RL} = - \mathbb E [ A_t^{R} \log\pi_\theta(a_t|s_t) ]

$$

PG-style OPD：

$$
\mathcal L_{OPD} = - \mathbb E [ A_t^{T} \log\pi_\theta(a_t|s_t) ]

$$

如果我们简单相加：

$$
\mathcal L = \mathcal L_{RL} + \lambda \mathcal L_{OPD}

$$

那么在最简单的情形下：

$$
\mathcal L = - \mathbb E [ ( A_t^R + \lambda A_t^T ) \log\pi_\theta(a_t|s_t) ]

$$

于是可以定义：

$$
A_t^{total} = A_t^R + \lambda A_t^T

$$

这就是一个非常自然的解释： Reward 给一个 Advantage。 Teacher 再给一个 Advantage。 最后两种学习信号共同推动 Policy。

**但“Loss 相加”和“Reward 相加”并不是一回事这里有一个非常容易混淆的地方。**

我们可以写：

$$
\mathcal L = \mathcal L_{RL} + \lambda \mathcal L_{OPD}

$$

如果两项恰好都是 Policy Gradient 形式， 数学上可能整理成：

$$
A^R+\lambda A^T

$$

共同加权：

$$
\log\pi

$$

但这并不意味着： 必须把 Teacher Signal 塞进 Environment Reward。 例如：

$$
r_t' = r_t^{env} + \lambda r_t^{T}

$$

然后再重新： 算 Return； 算 GAE； 训练 Critic； 这是另外一个层次的问题。 所以至少要区分：

$$
Objective-level combination

$$

与：

$$
Environment reward shaping

$$

它们并不是同一个概念。

**到这里终于可以回答最核心的问题：为什么有 Reward 以后还需要 Teacher？因为 Reward 只告诉你：**

终点好不好。 Teacher 可以告诉你： 从这里往哪个方向更像一条好路。 假设一个任务有： $1000$ 个可能动作序列。 Reward 可能只告诉你： trajectory 1: 0 trajectory 2: 0 trajectory 3: 0 ... trajectory 927: 1 Teacher 则可能直接告诉你： State 1: A 比 B 好。 State 2: C 明显不合理。 State 3: 应该优先 Search。

State 4: 这个 Token 概率太高了。 也就是说：

$$
Teacher drastically reduces the search space.

$$

**那反过来：既然 Teacher 信息这么丰富，为什么还需要 Reward？这个问题更有意思。**

假设我们只优化：

$$
D(q,\pi_\theta)

$$

最终会发生什么？ 理想情况下：

$$
\pi_\theta \rightarrow q

$$

也就是说： Student 越来越像 Teacher。 问题是： $q$ 并不一定等于：

$$
\pi^*

$$

Teacher 可能： 自己就会犯错； 某些任务上能力不足； 风格与真实 Reward 不完全一致； 对某些 state 判断错误； 不是任务真正的最优策略。 所以：

$$
Teacher is guidance, not ground truth.

$$

**Teacher 最大的危险：它可能给 Student 设一个天花板如果目标只有：**

$$
\pi_\theta\rightarrow q

$$

那么最完美的 Student 就是：

$$
\pi_\theta=q

$$

这意味着： Teacher 做不到的事情，Student 也没有动力去超过。 但 RL 的目标是：

$$
\max_\theta \mathbb E_{\tau\sim\pi_\theta} [ R(\tau) ]

$$

只要 Student 找到了一个：

$$
R(\tau)> R(\tau_T)

$$

的策略， RL 就会奖励它。 所以 Reward 保留了一个非常重要的东西：

$$
Possibility of surpassing the Teacher

$$

**于是整个问题变成了 Bias–Variance / Direction–Objective 的权衡可以非常粗略地理解：**

**Teacher Signal优点：**

$$
Dense

$$

$$
Low variance

$$

$$
Exploration efficient

$$

缺点：

$$
Potentially biased

$$

因为 Teacher 不一定最优。

**Reward Signal优点：**

$$
Directly aligned with task objective

$$

$$
Can surpass Teacher

$$

缺点：

$$
Sparse

$$

$$
High variance

$$

$$
Credit assignment difficult

$$

于是现代 Post-Training 越来越像是在解决：

$$
如何用 Teacher 降低方差和探索成本， 同时用 Reward 防止 Teacher 把 Policy 锁死。

$$

**所以“纯 RL vs 纯 Distillation”很可能本来就是一个错误问题这和我们前几篇技术思想史里看到的模式非常相似。**

人们很喜欢问： Long Context 还是 Memory？ 最后发现：

$$
Long Context+Memory

$$

更合理。 人们问： Planning 还是 Reactive Policy？ 最后发现：

$$
Planning+Reactive Control

$$

更合理。 现在又问： RL 还是 Distillation？ 很可能答案同样是：

$$
Reward + Teacher

$$

只是两种信号应该在什么时候、以什么比例、以什么形式组合， 仍然是一个开放问题。

**真正聪明的系统甚至不应该永远同样相信 Teacher假设训练早期 Student 很弱。**

Teacher： $q$ 远强于 Student：

$$
\pi_\theta

$$

那么此时 Teacher Signal 极其有价值。 可以：

$$
\lambda_T \gg 0

$$

强烈依赖 Teacher。 但随着 Student 变强：

$$
\pi_\theta\rightarrow q

$$

Teacher 提供的新信息越来越少。 甚至某些状态上：

$$
\pi_\theta

$$

可能已经超过 Teacher。 这时继续强迫：

$$
\pi_\theta\rightarrow q

$$

反而可能伤害学习。 所以一个非常自然的未来方向是：

$$
\lambda_T = f( Student competence, Teacher confidence, task reward, state )

$$

也就是说： 不是永远相信 Teacher，而是学习什么时候应该相信 Teacher。

**这其实又变成了一个 Meta-Control 问题Planning 那篇文章最后问：**

什么时候值得 Planning？ Memory 那篇文章最后问： 什么信息值得保存？ 这里的问题则变成： 什么时候值得听 Teacher？ 于是 Student 在一个 state 上可能需要判断： Teacher 很确定，而且比我强→ 多听 Teacher Teacher 与 Reward 冲突→ 更相信 Reward Teacher 自己不确定→ 少蒸馏我已经比 Teacher 强→ 逐渐退休 Teacher 这时候 Distillation 本身也不再是一个固定 Loss。

它开始成为：

$$
Adaptive Learning Policy

$$

**从这个角度看，OPD 真正有意思的地方不只是“蒸馏更强模型”OPD 最容易被理解成：**

一个强模型教一个弱模型。 但它真正更深的意义是： Teacher 开始进入 Student 自己的 Online Learning Loop。 传统 Distillation： Teacher → 生成 Dataset → Student 离线学习On-Policy Distillation： Student → 进入 Environment → 产生自己的 states → Teacher 在线提供 signal → Student 更新 → 再次进入 Environment

于是 Teacher 不再只是：

$$
Dataset Generator

$$

而变成：

$$
Learning-time Feedback Source

$$

这和 RL 的结构越来越接近。

**而 Agent 场景会让 OPD 变得尤其自然普通单轮任务中：**

$s$ 可能只是： Prompt + Prefix。 但 Agent 中： $s_t$ 包含的是： 自己之前采取的动作； Tool Output； Environment State； 失败尝试； Browser Observation； Memory； 当前 Subgoal。 也就是说： $s_t$ 高度依赖：

$$
\pi_\theta

$$

自己的历史行为。 因此 Agent 的：

$$
d_{\pi_\theta}

$$

与 Teacher 自己 rollout 的： $d_q$ 可能差得非常远。 这时候： 在 Student 自己访问到的 states 上让 Teacher 提供 signal 就变得特别重要。 这也是为什么 On-Policy Distillation 与 Agentic RL 有一种非常自然的结合。

**长时程 Agent 会把 Teacher 和 Reward 的差异放大到极致考虑一个：**

$500$ step 的任务。 最终 Reward： $R=0$ 提供的信息只有： 失败。 Teacher 却可以在第 37 步告诉你： 这个假设不合理。 第 81 步： 现在不应该继续 Search。 第 142 步： 应该先检查文件。 第 213 步： 这条路线之前已经失败。 这意味着：

$$
Horizon\uparrow \Rightarrow Dense guidance 的价值\uparrow

$$

尤其当环境 rollout 很贵时， Teacher 可以极大降低：

$$
Sample Complexity

$$

**但 Horizon 越长，盲目模仿 Teacher 的风险也越大因为 Teacher 一个很小的系统性偏差：**

$$
\epsilon

$$

如果持续作用几百步， 同样可能不断放大。 更严重的是： 如果 Teacher 在某一种长程策略上本身就有缺陷， 纯 Distillation 可能会把这种策略性错误完整传给 Student。 所以 Long-Horizon Agent 最终尤其需要：

$$
Teacher Guidance + Environment Verification + Task Reward

$$

Teacher 提供方向。 Environment 提供事实。 Reward 判断最终目标。

**于是我们开始看到一种新的“学习信号层级”未来 Agent 的学习可能不会只有一个：**

$R$ 而是同时存在多个层次。 例如： Token-level → Teacher distribution Action-level → Teacher preference / verifier Step-level → Intermediate reward Trajectory-level → Task success 不同信号拥有不同特点。 越局部：

$$
Dense

$$

但越可能：

$$
Biased

$$

越接近最终 Outcome：

$$
Objective-aligned

$$

但越：

$$
Sparse

$$

所以真正的问题开始从： 用哪个 Signal？ 变成： 不同时间尺度的 Signal 应该如何组合？

**回头看，整个历史其实是一个钟摆可以把这几十年的历史画成：**

Behavior Cloning ──────────────────────── Expert trajectory → Supervised learning “专家怎么做，我就怎么做” → Distribution Shift ──────────────────────── Student makes mistakes → enters unseen states “只学专家状态不够” → DAgger ────────────────────────

Student rollout → Ask expert on student states “在自己会遇到的地方问专家” → Reinforcement Learning ──────────────────────── Trajectory → Reward “不告诉你怎么做， 只告诉你最后好不好” → RLHF ──────────────────────── SFT + Reward Optimization + Reference Constraint

“模仿和 Reward 从来没有真正分开” → Knowledge Distillation ──────────────────────── Teacher distribution → Student distribution “不要只学标签， 直接学习 Teacher 的完整偏好” → On-Policy Distillation ──────────────────────── Student rollout → Teacher evaluates student states → Dense teacher signal

“在 Student 自己的 Distribution 上蒸馏” → RL + OPD ──────────────────────── Teacher: 告诉你局部方向Reward: 告诉你最终目标“既减少无意义探索， 又保留超过 Teacher 的可能”

**所以“纯 RL”为什么总会重新遇见 Imitation？因为它们解决的是两个完全不同的问题。**

RL 回答：

$$
What is ultimately good?

$$

Imitation / Distillation 回答：

$$
What direction currently looks promising?

$$

只有 Reward： 目标正确，但搜索可能极其低效。 只有 Teacher： 搜索高效，但目标可能被 Teacher 的偏差限制。 所以最终自然会出现：

$$
Teacher for direction + Reward for correction

$$

**而这可能才是 On-Policy Distillation 真正的历史位置如果只从算法名来看：**

OPD 好像只是： 又一种 LLM Distillation 技术。 但如果从这几十年的技术思想史来看，它其实处在一个非常有意思的位置。 Behavior Cloning 发现： Expert Demonstrations 很有用。 DAgger 发现： 但你必须在 Learner 自己的状态上教它。 RL 发现： 不能永远依赖 Expert，最终还是应该优化真实 Outcome。 Knowledge Distillation 发现： Teacher 可以提供远比单个 Demonstration 丰富的 Distribution Signal。

OPD 最后把这些东西重新组合：

$$
Student Policy Distribution + Teacher Dense Guidance + Environment Interaction

$$

如果再加入 Task Reward：

$$
On-Policy Distillation + Reinforcement Learning

$$

就形成了一个非常自然的现代综合。

**这段历史真正的 Punchline最开始，我们认为学习是：**

复制专家的行为。 后来我们认为学习应该是： 不要问专家，自己根据结果探索。 再后来我们发现： 如果已经有人知道答案，完全从零探索是一种巨大的浪费。 但我们同时又知道： 如果永远只听专家，就永远受限于专家。 所以最终真正成熟的学习系统可能不会选择：

$$
Imitation \quador\quad RL

$$

而会选择：

$$
Imitation for guidance + RL for autonomy

$$

或者用一句更加直观的话： Teacher 告诉你“别人会怎么做”，Reward 告诉你“这样做到底好不好”。

**和前几篇技术思想史放在一起，会看到一个越来越明显的规律Memory 的历史最终发现：**

不是保存得越多越好，而是要学会决定什么值得记。 Planning 的历史最终发现： 不是想得越远越好，而是要学会决定什么时候值得 Planning。 Tool Use 的历史最终发现： 不是把所有能力塞进一个模型，而是让 Policy 学会什么时候调用什么能力。 而 RL 与 Distillation 的历史最终发现： 不是 Teacher 越强越好，也不是 Reward 越纯粹越好，而是要学会什么时候相信什么学习信号。 所以这整个系列似乎正在慢慢汇聚到同一个主题：

$$
Selective Control

$$

Agent 不只是在学习： 做什么。 它还在学习： 什么信息值得保留？ 什么未来值得计算？ 什么工具值得调用？ 什么 Teacher 值得相信？ 最终真正强大的智能体，也许并不是一个拥有无限： Memory； Compute； Tools； Teacher； 的系统。 而是一个能够在有限资源下持续回答： 这一刻，到底什么最值得影响我的下一步？ 这可能才是 Long-Horizon Intelligence 最核心的问题。
