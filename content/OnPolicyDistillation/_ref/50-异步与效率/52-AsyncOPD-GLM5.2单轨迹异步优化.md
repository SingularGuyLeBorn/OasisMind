---
title: "GLM-5.2:单轨迹异步优化,把 RL 从 GRPO 拉回到 value-based PPO - 知乎"
topic: AsyncOPD
source: https://zhuanlan.zhihu.com/p/2060064015070631472
author: Lei Tian
votes: 44
chars: 8031
---

​目录收起零、背景（为啥又从 GRPO 转回到了 PPO?）一、PPO 和 GRPO 的本质区别到底是什么（有背景知识的同学可以直接跳到第二章）先看它们共享的东西:clipped surrogate 目标优势 到底靠什么算出来二、问题动机:GRPO 的"分组采样"在异步场景下,结构上就是错的三、核心 idea：这次 PPO 的重要性采样和经典 PPO 有什么不一样？3.1 PPO的裁剪3.2 value model四、实验结果或亮点1. 数学推理2. Agentic coding3. 训练稳定性:GRPO 会崩,SAO 能稳跑上千步。 4. value model 消融5. 在线学习模拟:一句话结论论文元信息
标题:Single-Rollout Asynchronous Optimization for Agentic Reinforcement Learning
arXiv:2607.07508(v1)
我读这篇工作的动机很明确，带着两个很具体的问题来读:

为啥又从 GRPO 转回到了 PPO?
这次的 PPO 和之前的 PPO 有啥异同? 两个问题先放结论： 第一个问题：不是GRPO效果不行了或是PPO效果又反超了。而是在agentic任务中，异步RL（rollout出来一条训一条）更高效，异步RL最理想的情况就是single-rollout，那自然只能使用PPO而非GRPO； 第二个问题：内核都是经典PPO，这次针对异步RL加了(1)重要性采样 + (2)几个value model的适配策略；

## 零、背景（为啥又从 GRPO 转回到了 PPO?）大模型的后训练(post-training)现在越来越依赖 RL。过去主流的 RL 管线是同步、批次交错(synchronous, batch-interleaved)的:policy 先生成一整批 rollout,等这批全部收齐,才开始做一次优化更新。

这套同步做法在 agentic 和 coding 这类任务上有个致命的效率问题:rollout 的长度极不均匀。短的轨迹几步就跑完,长的轨迹(比如一个要跑 300 轮的 SWE-Bench 任务)会拖成"长尾掉队者(straggler)"。同步管线必须等最慢那条跑完才能开训,于是一大片 GPU 就在那儿空转干等。论文引的数据是:rollout 阶段能占到整个训练步时长的 50%~80%。 异步 RL(asynchronous RL) 就是来救这个场景的:rollout 一条一条产出来,产出一条就立刻喂进训练,不用等整批。这样 GPU 利用率和 wall-clock 效率都能提上去。AReaL [2505.24298]、ROLL Flash [2510.11345]、Async RLHF [2410.18252] 都是这条线上的工作。

但论文一针见血地指出:现有异步 RL 系统大多只顾着"吞吐量(throughput)",把"训练稳定性"和"任务效果"这两件事晾在一边没人管。 这个工作就是想补的正是这块空白。 这篇工作的核心场景是"异步 agentic RL"。 论文后面所有的设计取舍,都要放到"异步 + agentic"这个约束下才讲得通。大家谨记这个大前提；

## 一、PPO 和 GRPO 的本质区别到底是什么（有背景知识的同学可以直接跳到第二章）

### 先看它们共享的东西:clipped surrogate 目标PPO 和 GRPO 其实共用同一个"带裁剪的代理目标(clipped surrogate objective)"骨架。给定一个 batch,统一的优化目标是:

$\mathcal{L} = \mathbb{E}\left[\frac{1}{|y|}\sum_{t=1}^{|y|} \min\Big(r_t(\theta)\,\hat{A}_t,\ \text{clip}\big(r_t(\theta),\,1-\epsilon,\,1+\epsilon\big)\,\hat{A}_t\Big)\right]$ 其中概率比(probability ratio)是: $r_t(\theta) = \frac{\pi_\theta(y_t \mid q, y_{<t})}{\pi_{\theta_{old}}(y_t \mid q, y_{<t})}$

它的物理含义是： $r_t(\theta)$ 衡量"当前 policy 比旧 policy 更倾向于选这个 token 的程度"。 $\hat{A}_t$ 是这个 token 的优势(advantage),表示"这一步做得比期望回报（对于GRPO是通过平均值算出来的，对于PPO则是用value model算出来的）好还是差"。裁剪(clip)把 $r_t$ 限制在 $[1-\epsilon, 1+\epsilon]$ 里,防止一步更新迈太大扯崩训练。 $\epsilon$ 是裁剪超参。

这个骨架 PPO 和 GRPO 都用。它们真正的分水岭,在于 $\hat{A}_t$ 这个优势是怎么算出来的。

### 优势 $\hat{A}_t$ 到底靠什么算出来论文原文的表述是:"PPO 和 GRPO 的根本区别在于是否需要用辅助的价值网络(auxiliary value networks)来估计优势函数 $\hat{A}_t$ 。"
PPO 的做法:训一个 value model(critic)。 标准 PPO 用 Actor-Critic 架构,除了 policy(actor)之外,还要单独训一个价值函数(critic) $V_\phi$ ，专门用来估计"当前状态往后能拿到的期望回报"。这个 critic 通过最小化价值误差来优化:

$\mathcal{L}^{VF}_\phi = \mathbb{E}\big[(V_\phi(q, y_{<t}) - R)^2\big]$ 这里 $R$ 是累积奖励。有了 critic,PPO 用广义优势估计(Generalized Advantage Estimation, GAE)来平衡偏差和方差,把优势算成一串时序差分误差(TD error)的指数加权和: $\hat{A}^{GAE}_t = \sum_{l=0}^{|y|-t-1} (\gamma\lambda)^l\, \delta_{t+l}, \qquad \delta_t = r_t + \gamma V_\phi(s_{t+1}) - V_\phi(s_t)$

它的物理含义也很明确： $\delta_t$ 是"这一步的即时奖励 + 下一状态的估值 − 当前状态的估值",衡量这一步比 critic 原本预期的好多少。GAE 把从当前往后每一步的这个 $\delta$ 用 $(\gamma\lambda)^l$ 逐步打折累加起来,得到一个既不太偏、方差又不太大的优势估计。代价就是:这个 value model 得维护一份和 policy 差不多大的参数副本,训练时的显存占用基本翻倍(doubling the memory footprint),算力开销也涨。 这就是当年大家嫌弃 PPO 的核心原因。

GRPO 的做法:干脆不要 critic。与其费劲训一个 critic 来当基线(baseline),不如对同一个 prompt 采一组(group) 回答,拿这一组回答奖励的组内平均值当基线,谁比组内平均高谁的优势就为正。这样一来 critic 就被彻底省掉了,显存和算力都省下来,这也是 GRPO 这两年火遍全行业的直接原因。 PPO = 训一个 critic 来估优势(有 value model,显存翻倍,但优势估得细);
GRPO = 用一组样本的组内均值当基线来估优势(无 value model,省显存,但要为每个 prompt 采一组样本)。 
PPO和GRPO的差异就在于"要不要养一个 critic"这条根本路线的分岔。而GLM-5.2中重拾PPO就是在异步场景下重新选择了"养 critic"这条路。

## 二、问题动机:GRPO 的"分组采样"在异步场景下,结构上就是错的这一节直接回答第一个问题:为啥又从 GRPO 转回 PPO?

理由一:分组采样会制造"延迟驱动的 off-policy"。 GRPO 要求同一个 prompt 的一整组回答(比如 8 条 rollout)全部生成完,才能算组内均值、才能喂进训练。可是在 agentic 场景里这组样本的长度天差地别。于是这一组数据必须等最慢那条跑完才能开训。等待期间,rollout 引擎可能已经更新了好几个版本,导致这批数据相对当前 policy 已经"过时"了,off-policy 程度被这个"等待"硬生生放大。论文把这个叫"延迟驱动的 off-policy 行为(latency-driven off-policy behavior)"。而单轨迹(single-rollout)采样天然没这个问题:一条 rollout 产出来,立刻喂进训练,不用等任何人。
理由二:分组采样和"在线 / 复杂 agentic 场景"根本不兼容。 很多真实场景里,环境对每个 prompt 只给一条轨迹的反馈(single trajectory feedback per prompt)。在线学习(online learning)就是典型:用户对一次交互给一个反馈,你没法对同一个 prompt 采 8 条来凑一个组。GRPO 的整个优势估计都建立在"组内相对奖励"上,这时候组都凑不出来,GRPO 就直接失效了。而 value-based 的方法只要有一个 critic 就能对单条轨迹估优势,天然适配这种场景。

这就是"为啥转回 PPO"最本质的回答:不是GRPO效果不行了，PPO效果又反超了。而是在agentic任务中，异步RL（来一条训一条）更高效，异步RL最理想的情况就是single-rollout，那自然只能使用PPO而非GRPO；

## 三、核心 idea：这次 PPO 的重要性采样和经典 PPO 有什么不一样？

![](../images/b0910c77d32f0fd720c969591440wjpg.jpg)

论文提出的方法叫 SAO(Single-rollout Asynchronous Optimization,单轨迹异步优化)。它与经典PPO有两点不同： 重要性采样；
value model； 接下来我分别展开；

### 3.1 PPO的裁剪经典 PPO的重要性采样长什么样

异步 RL 的头号难题是 "policy lag(策略滞后)":生成数据的 rollout 模型,和正在被更新的训练模型,不是同一个版本,中间差了好几拍。为了纠正这种 off-policy 偏差,大模型上的解耦 PPO(decoupled PPO) 会同时维护三个模型（想要了解这三个模型的差异，看参考【OPD方法】MOPD ：把多老师蒸馏到一个student模型中这篇文章中的「四、技术形式」这一节）: 当前 policy $\pi_\theta$ 
旧 policy $\pi_{\theta_{old}}$ 
rollout policy $\pi_{rollout}$

其中 $\frac{\pi_\theta}{\pi_{\theta_{old}}}$ 用来做"滞后 off-policy 校正", $\frac{\pi_{\theta_{old}}}{\pi_{rollout}}$ 用来做"训练-rollout 不匹配校正"。 那么问题来了，在异步 RL 里,一条轨迹在生成过程中,rollout 引擎可能已经更新了好几个版本。 想精确追踪 $\pi_{\theta_{old}}$ 的行为概率就变得极其昂贵,你得存一整串历史 checkpoint $\{\pi_{\theta_{old}^{(1)}}, \dots, \pi_{\theta_{old}^{(N)}}\}$ ,工程上根本不可行。

这次GLM-5.2是怎么做的？ 它提出 DIS(Direct Double-Sided Importance Sampling,直接双边重要性采样),做了两处关键改动。 改动一：直接砍掉 $\pi_{\theta_{old}}$ ,只用 $\pi_{rollout}$ 当行为代理。 概率比直接算成:

$$r_t(\theta) = \frac{\pi_\theta}{\pi_{rollout}} = \exp\big(\log \pi_\theta(a_t \mid s_t) - \log \pi_{rollout}(a_t \mid s_t)\big) \tag{2}$$换言之， $\pi_{rollout}$ 的 log 概率在 rollout 阶段本来就顺手算出来存在日志里了,直接拿来用就行,不用再单独跑一遍旧 policy 推理,也不用维护那一大串历史 checkpoint。代价是接受"一点可控的 off-policy 偏差",换来计算复杂度的大幅下降。

改动二：双边 token 级掩码(double-sided masking)，而不是经典 PPO 的单边裁剪。 这是和经典 PPO 差别最大、也最容易看走眼的一处,我讲细一点。 经典 PPO 的裁剪是"单边(one-sided)、且是 clip(截断到边界)":它只在特定情况下裁剪那些 off-policy 的 token，也就是当 $(A > 0,\ r_t(\theta) > 1+\epsilon_h)$ 或 $(A < 0,\ r_t(\theta) < 1-\epsilon_l)$ 时,把 $r_t$ 截断到边界值上,梯度还是有的,只是被限幅。
GLM-5.2的 DIS 是"双边(double-sided)、且是 mask(整个扔掉)":它把信任域死死限定在 $[1-\epsilon_\ell,\ 1+\epsilon_h]$ 这个区间内,任何落在区间外的 token,直接从梯度计算里彻底剔除(masked,梯度置零),而不是截断到边界。

翻译一下，token 的概率比在信任域内,就原样保留梯度。一旦越界,梯度直接归零,当这个 token 不存在。这比 clip"截断到边界仍保留一点梯度"要激进得多。论文说这种更激进的裁剪反而更能规整更新步长,在异步场景下给出更稳的训练。

### 3.2 value model经典 PPO 只是"有一个 critic + GAE"就完事了,但要在 750B 级别的大模型 + 异步单轨迹场景下把 critic 训稳,论文发现远远不够,于是加了四个适配策略。

先说一个大前提，单轨迹优化天然梯度方差极大,和 REINFORCE 一个毛病。要压方差,就必须有一个足够好的 value model。所以下面四个技巧,全都是围绕"怎么得到一个足够好、足够稳的 critic"。
适配策略一:Faster Value Update，critic 比 policy 更新得更勤(K=2)。 论文发现单轨迹 RL 不稳的主因,是 policy 和 value 之间的相互依赖:critic 估不准 → 优势有噪声 → policy 更新被带崩。对策是解耦两者的更新频率:policy 每更新 1 次,value 网络 $V_\phi$ 就更新 K 次，论文取 K=2。这样 critic 能更快追上当前 policy 的变化,再拿去算优势时噪声更小。

做法有点像GAN里面，生成器更新K次，D更新一次，保持同频；但动机完全不同哈～
适配策略二:Frozen-Attention，冻结 critic 的注意力层,只训 MoE。 论文在预实验里发现 value model 训练不稳,而且 critic 的梯度范数明显比 policy 大得多。进一步拆解定位到:不稳定主要来自 Full Attention 层,而 MoE 层是稳的。于是对策很直接:RL 训练时冻结 $V_\phi$ 里注意力模块的参数,只优化 MoE 投影层。论文的猜想是预训练好的注意力权重已经有足够的语义能力去"看"相关 token,把优化限制在 MoE 层等于给 critic 做了正则。

适配策略三:Skip-Observation Token-level GAE，专为 agentic 轨迹设计的优势估计。 agentic 轨迹长这样: $T = [a_0, o_0, a_1, o_1, \dots]$ , $a_i$ 是模型自己生成的动作, $o_i$ 是环境反馈(模型没生成、是环境塞进来的)。经典 GAE 会去算相邻 token 之间的价值差,但从动作结尾 $a_{i,\text{end}}$ 跨到观测开头 $o_{i,\text{start}}$ 这一步是"断裂"的 —— 模型根本没生成 $o_i$ ,让 critic 去预测一个外部环境状态的价值只会引入噪声。

对策则是 跳过环境反馈 token,把当前动作的价值直接连到下一个动作的价值上。设 $a_{i,N}$ 是动作 $i$ 的最后一个 token, $a_{i+1,0}$ 是下一个动作的第一个 token: $\hat{A}(a_{i,N}) = \delta + \gamma\lambda\,\hat{A}(a_{i+1,0})$ $\delta = r_t + \gamma V(a_{i+1,0}) - V(a_{i,N})$ 对应的物理含义就是：优势的传递"绕开"了观测 token,只在模型自己生成的动作之间流动,把环境反馈的随机性过滤掉了。

适配策略四: Scaling Value Pretraining，扩大 value 预训练数据。 论文发现 value 估计的"冷启动(cold start)"是个主要瓶颈:critic 一开始估得太差,后面 Faster Update 和 TTUR 机制都发挥不出来。对策是大幅增加 value model 预训练语料的规模,给 critic 一个稳健的初始化。

## 四、实验结果或亮点

![](../images/b7475946fa0c6015fd0dc00b1440wjpg.jpg)

论文用 Qwen3-30B-A3B(-Thinking-2507)当 backbone 做主实验(GLM-5.2 是真实落地),在数学推理和 agentic coding 两类任务上评测。挑最核心的几条讲。

### 
1. 数学推理全面超过 GRPO 及其变体(Table 1,准确率 %)。

| 方法 | AIME2025 | BeyondAIME | HMMT Nov 2025 | IMOAnswerBench |
|---|---|---|---|---|
| GRPO (w/ python) | 84.2 | 54.8 | 76.0 | 55.8 |
| GRPO (+ DIS) | 93.5 | 70.8 | 84.0 | 70.0 |
| SAO (w/ DIS only) | 94.2 | 71.5 | 86.7 | 71.3 |
| SAO(完整) | 97.3 | 74.8 | 88.3 | 74.0 |

看两个细节:一是光把 DIS 加到 GRPO 上(GRPO + DIS)就有大幅提升,说明双边掩码这个稳定性组件本身很值钱;二是在 GRPO + DIS 的基础上,再换成单轨迹 + value model(完整 SAO)又能继续涨,四个 benchmark 上分别再 +2~4 个点。两块贡献是叠加的。

### 2. Agentic coding(SWE-Bench Verified)上同样领先(Table 2)。在真实的 agentic 场景(OpenHands、最多 300 轮、128k 上下文)里,SAO 相对 GRPO(w/ DIS)再涨 2.8 个点。

| 方法 | SWE-Bench Verified |
|---|---|
| Qwen3-30B-A3B | 23.0 |
| + GRPO (w/ DIS) | 27.0 |
| + SAO | 29.8 |

### 3. 训练稳定性:GRPO 会崩,SAO 能稳跑上千步。 论文的稳定性对比是最能说明问题的证据之一:vanilla GRPO 大约 160 步就崩溃;加了 DIS 的 GRPO 能稳定训练,和 SAO 在前期表现相当;但大约 400 步之后 SAO 和 GRPO(w/ DIS)出现明显分化,SAO 继续稳定上涨。另外vanilla VAPO(不带 DIS)大约 90 步就崩,再次印证 DIS 对异步稳定性的关键作用。

### 4. value model 消融四个适配策略每个都不冗余(Table 4,AIME2025/BeyondAIME 准确率 %)。

| 配置 | AIME2025 | BeyondAIME |
|---|---|---|
| SAO(完整) | 97.3 | 74.8 |
| SAO w/o Faster value(K=1) | 95.0 | 69.8 |
| SAO w/o Frozen attention(全参训 critic) | 90.6 | 74.5 |
| Vanilla VAPO(w/o DIS) | 91.3 | 69.0 |
| Running mean baseline(滑窗均值当基线) | 79.8 | 55.3 |

最值得看的是最后一行:用"滑动窗口内近期奖励的均值"当基线(即不训 critic、拿历史均值凑合)只有 79.8/55.3,远低于完整 SAO 的 97.3/74.8。 这直接证明了论文的核心主张 —— 在单轨迹场景下,一个训练良好的 value model 是必要的,拿简单基线糊弄是不够的。 这也是"回到 PPO(养 critic)"这条路线价值的最硬证据。

### 5. 在线学习模拟:GRPO 直接出局,SAO 靠 critic 快速适应(§4.5)。 论文设计了一个在线写作任务:奖励标准会依次切换偏好三种文风(cute、chuunibyou、classical),用 GLM-4.7 当裁判打 $r = r_{quality} \times r_{style} \in \{0,1\}$ 。关键点:这种"每个 prompt 只给一条轨迹反馈"的在线场景,GRPO 的组内相对奖励机制根本没法用。 而 SAO 靠 value critic 能对单条轨迹估优势,每次奖励偏好切换后都能快速重新对齐策略,恢复速度明显快过"滑窗均值基线(128 窗口)"。这是"为啥转回 PPO"在在线场景下的最直观演示。

## 一句话结论SAO 的核心洞察是:GRPO 的"分组采样 + 无 critic"在异步、在线、单轨迹反馈的新场景下结构性失效,于是它把被抛弃的 value-based PPO 请了回来。用单轨迹替代分组、用砍掉旧 policy 的双边掩码重要性采样(DIS)稳住异步 off-policy、用四个适配策略(K=2 快更新、冻结注意力、跳观测 GAE、扩大 value 预训练)把大模型上的 critic 真正训稳,最终在数学推理和 agentic coding 上全面超过 GRPO 及其变体,能稳跑上千步,并成功落地到 GLM-5.2(750B-A40B)的 agentic RL 管线。

送礼物还没有人送礼物，鼓励一下作者吧编辑于 2026-07-14 14:18・北京大语言模型[话题]GLM5.2GRPO算法​赞同 44​​2 条评论​87 ​2 ​分享​申请转载​​