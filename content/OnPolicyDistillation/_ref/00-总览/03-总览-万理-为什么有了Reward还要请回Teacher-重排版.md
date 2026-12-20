---
title: "改写版 · 为什么有了 Reward, 我们还是不断把 Teacher 请回来"
source: https://zhuanlan.zhihu.com/p/2091145869794068287
author: 万理的探求者(原文)· 改写版
---
# 为什么有了 Reward, 我们还是不断把 Teacher 请回来

最近学习强度有点高, 知识储备从RL更新到了 OPD 有两个词一直在我脑海中萦绕, Reward Teacher, 仿佛两个星系, 互相吸引, 交融.像是一种反馈的不同表现形式. 于是我就想探寻一下这个历史, 结果发现 从很早很早二者就开始交融了. 那么我们就从 模仿学习开始, 探寻一下这一段历史的脉络

Reward 和 Teacher 看起来很像, 都是对当前动作的反馈 , 但是区别在于 Reward就是一个对错二元的结果 , 而Teacher会给当前这一步动作打分, 以及同一状态下其他可选动作分别可以打多少分. 但是 当过程奖励本身由奖励模型给出时, 这个奖励模型其实已经在扮演一种 Teacher 的角色, 那么 奖励模型和 教师模型 的区别在哪里?
答案是 要看损失函数
就是 对于一个对象 打分 那就是 reward 不管这个reward是一个 verifier还是一个模型给出的

对于一个对象 是 用交叉熵 算相似度 那就是 teacher

我感觉还有更本质的说法,但我想不到了, 只能写出这种了

## 1. Behavior Cloning 是最直观的学习信号

假设有一个专家策略 $\pi_{E}(a|s)$, 它决定在状态 $s$ 下采取动作 $a$. 收集很多专家轨迹 $D_{E}=\{(s_{1},a_{1}),(s_{2},a_{2}),\dots\}$, 最朴素的做法就是: 专家在 $s$ 下做了 $a$, 我也学着在 $s$ 下做 $a$. 这就是 Behavior Cloning.
目标函数为

$$
\mathcal L_{\text{BC}}=-\mathbb E_{(s,a)\sim D_{E}}[\log\pi_{\theta}(a|s)]

$$

展开就是对专家数据集求平均:

$$
\mathcal L_{\text{BC}}=-\frac{1}{N}\sum_{i=1}^{N}\log\pi_{\theta}(a_{i}|s_{i})=-\mathbb E_{(s,a)\sim D_{E}}[\log\pi_{\theta}(a|s)]

$$

进一步把 $\pi_{\theta}$ 展开:

$$
\mathcal L_{\text{BC}}=-\frac{1}{N}\sum_{i=1}^{N}\log\frac{\exp(z_{a_{i}}/\gamma)}{\sum_{a'\in V}\exp(z_{a'}/\gamma)}

$$

其中 $N$ 是专家轨迹条数, $(s_{i},a_{i})$ 是第 $i$ 条状态-动作对, $p_{\theta}(a|s)$ 是学生模型在状态 $s$ 下对动作 $a$ 的输出概率, 用 softmax 写就是

$$
p_{\theta}(a|s)=\frac{\exp(z_{a}/\gamma)}{\sum_{a'\in V}\exp(z_{a'}/\gamma)}

$$

$z_{a}$ 是学生模型给动作 $a$ 的原始输出分数(logit), 越大说明模型越偏爱这个动作; $V$ 是全部可选动作; $\gamma$ 是温度, softmax 算概率前要先把 logit 除以它. $\gamma$ 大分布会平, 各动作概率差距被压缩, $\gamma$ 小分布会尖, 概率集中在最可能的那一个上. 其中 $\mathbb E$ 表示对专家数据集求期望. 因为 $D_{E}$ 就是专家的状态-动作分布, 所以

$$
\mathbb E_{(s,a)\sim D_{E}}[\log\pi_{\theta}(a|s)]
=\sum_{a} \pi_{E}(a|s)\log\pi_{\theta}(a|s)

$$

如果动作是文本里的 Token(记为 $y_{t}$), 它就是我们熟悉的 SFT 目标: $\mathcal L_{\text{SFT}}=-\sum_{t}\log\pi_{\theta}(y_{t}|x,y_{<t})$.**LLM 的 SFT, 本质上就是大规模的 Behavior Cloning.**
这种学习信号就很清楚. 比如专家告诉你: 当前代码运行失败, 报 ImportError, 正确动作是先检查 package 是否安装. 模型不需要自己探索十条路线, 它直接拿到 $(s,a^*)$, 于是 $\pi_{\theta}(a^*|s)$ 提高. 每个状态都有明确的局部目标, 相比「任务最后只给 Success=0」, Teacher 的信息量高得多. 这就是模仿学习的巨大优点: 监督信号很密集.
当然他也是有缺陷的: **Distribution Shift**、 学生的上限被专家锁死、学得像可能并不一定是对的.

## 2. BC 缺陷一:  Distribution Shift

训练时, 模型看到的状态来自专家: $s\sim d_{\pi_{E}}$($d_{\pi_{E}}$ 是专家实际访问的状态分布). 但部署时, 模型看到的状态来自自己: $s\sim d_{\pi_{\theta}}$. 而通常 $d_{\pi_{E}}\neq d_{\pi_{\theta}}$.
举个直观的例子. 专家轨迹是 A → B → C → D → Success, Behavior Cloning 照着学. 但部署时模型在 B 犯了个小错误, 走到了 X. 训练数据里根本没有「X 之后怎么办」, 因为专家从不会跑到 X. 模型只能乱猜: X → Y → Z, 越来越陌生. 一个小错误被不断放大, 这就是经典的 **Compounding Error(误差累积)**.
把这个误差写成概率会更直观: 设第 $t$ 步出错的概率为 $\epsilon_{t}$, 那么一条长度为 $T$ 的轨迹「全程不犯错」的概率是

$$
P(\text{success})=\prod_{t=1}^{T}(1-\epsilon_{t})

$$

若每步错误率都近似为 $\epsilon$, 成功率约为 $(1-\epsilon)^{T}\approx e^{-\epsilon T}$, 它随 $T$ 指数衰减. 步数越长, 任何一个小错误都越容易把轨迹带离专家分布.
短序列里这个问题还不明显. 假设任务只有 3 步, 每步正确率 0.99, 整条轨迹成功率约 $0.99^{3}\approx0.97$, 还不错是吧. 但如果任务有 500 步: $0.99^{500}\approx0.0066$, 即使每步 99% 正确, 整轨成功率也接近 0.**在Agent时代, 你不能只教模型在专家走过的路上怎么走, 因为模型真正需要学的是「自己走偏以后怎么办」.**
这说起来不难, 就让学生自己走, 拿一大堆他自己走出来的状态去问教师下一步应该咋做. 这就是 **DAgger(Dataset Aggregation, 数据集聚合)**: 让 Teacher 到学生的状态上来教.
DAgger 的核心思想: **不要只在专家的状态分布上向专家学习, 应该让 Learner 自己跑, 然后在它自己跑出来的状态上去问专家.**
把这一步写成更新式. 第 $k$ 轮, 学生策略为 $\pi_{\theta_{k}}$, 先在它自己的状态分布 $d_{\pi_{\theta_{k}}}$ 上采样, 再让专家在这些状态上给标签:

$$
\theta_{k+1}=\arg\min_{\theta}\; \mathbb E_{s\sim d_{\pi_{\theta_{k}}},\,a\sim \pi_{E}}\left[-\log \pi_{\theta}(a|s)\right]

$$

它和 Behavior Cloning 的差别在于期望下的状态分布从 $d_{\pi_{E}}$ 换成了 $d_{\pi_{\theta_{k}}}$. 训练数据不再只覆盖专家自己会走到的状态, 而是覆盖学生当前策略实际会走到的状态.
具体流程是: 学生先自己 rollout, 走进那些它真正会遇到的状态, 再请专家在这些状态上演示动作(可以理解为: 教师在这里就是打 label 的); 专家的演示加入训练集, 学生据此更新, 下一轮继续. 学生走到哪, 专家就教到哪.
效果上, DAgger 的价值可以粗略说成: 只要专家能在学生犯错的位置上给出正确动作, 学生的误差随轨迹长度近似线性增长, 而普通 BC 的误差可以按 $O(\epsilon T^{2})$ 放大. 也就是说, DAgger 把「学生能接近老师多少」这个问题, 从「分布永远对不上」变成了「每次偏离都能被拉回来」.
普通 Behavior Cloning 里, Teacher 在专家熟悉的状态上教学生; DAgger 里, Teacher 在学生真正会遇到的状态上教学生. 也就是把教学地点从 Expert-policy states 挪到 Learner-policy states.
这个思想非常重要. 二十多年以后, 它会以一种非常熟悉的形式重新出现在 On-Policy Distillation 里. DAgger 和 OPD 两者有大量技术差异, 但它们殊途同归: **不要只给学生一份离线的专家答案, 让学生先进入自己会遇到的状态, 然后在那里请教师教它.**

## 3. BC 缺陷二: 学生的上限被专家锁死

**第二个缺陷是学生的上限被专家锁死**. $\pi_{\theta}$ 最多逼近 $\pi_{E}$, 没有动力超过; 而且即使不犯错, 学生也只是学会了「像专家」, 未必学到任务真正要的正确性.
再具体一点说, 教师本身就是训出来的模型,是有偏的. 老师的示范里可能混着板书不规范的推导, 过时的写法, 甚至错误的习惯. 学生照单全收, 看起来很像, 实际并不正确. 比如老师在某道题里写了一个不规范的 softmax 记号, 学生学到的是「形式很像」, 而不是「哪里算错了」. 这就是为什么「像」和「对」必须分开.
那怎么突破这个上限? 答案就是引入 RL, 它给学生一条超过老师的路.
把两个目标写出来就清楚了. 行为克隆优化的目标是

$$
\min_{\theta}\; D_{\mathrm{KL}}(\pi_{E}\|\pi_{\theta})

$$

注意: 交叉熵和 KL 只差一个与专家有关的常数项, 把两个写到一起就清楚了.

$$
D_{\mathrm{KL}}(\pi_{E}\|\pi_{\theta})
=\sum_{a} \pi_{E}(a|s)\log\pi_{E}(a|s)-\sum_{a} \pi_{E}(a|s)\log\pi_{\theta}(a|s)
=\underbrace{-H(\pi_{E})}_{\text{专家熵(常数)}}-\underbrace{\sum_{a} \pi_{E}(a|s)\log\pi_{\theta}(a|s)}_{\text{交叉熵}}

$$

所以: 交叉熵 = KL 散度 + 专家熵. 专家固定时, $H(\pi_{E})$ 是常数, 优化时只是平移, 不改变最优解的位置.
它的最优解是 $\pi_{\theta}=\pi_{E}$, 学生最多做到和老师一样. 而 RL 优化的是

$$
\max_{\theta}\; \mathbb E_{\tau\sim\pi_{\theta}}[R(\tau)] = \mathbb E_{\tau\sim\pi_{\theta}}[R(\tau)]=\sum_{\tau}\pi_{\theta}(\tau)R(\tau)

$$

其中 $\pi_{\theta}(\tau)$ 是学生策略生成轨迹 $\tau$ 的概率(即每一步动作概率的连乘), $R(\tau)$ 是该轨迹的奖励.

只要出现一条轨迹 $\tau$, 使得 $R(\tau)>R(\tau_{E})$, 这个策略就比老师更好, RL 会把它的概率继续推高. 这就是 Reward 保留的东西: **Possibility of surpassing the Teacher(超越教师的可能性).**
举个具体例子. 一个 Coding Agent 的老师只会「先改代码再跑测试」的常规修法, 学生照学到手也就是这个水平. 但如果某个任务里, 「先写失败测试再改」能更快定位错误, RL 会因为这个策略拿到更高奖励而保留它, 这是老师没走过的路, 学生却因此更强.
那如果高分轨迹和老师不像怎么办? **这正是要权衡的地方**. 这就是 RLHF 要处理的事: 在「像老师」和「得高分」之间加一个 KL 约束:

$$
\max_{\theta}\; \mathbb E[R(\tau)]-\beta\, D_{\mathrm{KL}}(\pi_{\theta}\|\pi_{\text{ref}})

$$

$\beta$ 控制「允许偏离多少」. $\beta$ 大就贴近老师, 小就允许叛逆. 这样既防止为了分数跑偏(reward hacking), 也保留超越的空间.
「引入 RL」通常以联合目标的形式 $\mathcal L=\mathcal L_{BC}+\lambda\mathcal L_{RL}$, 让 BC 稠密但有上限的信号, 和 RL 稀疏但无上限的信号一起工作; 也可以分阶段, 先 BC 打底, 再上 RL 突破. (是不是有那么点先SFT再RL的味道? )
另外, $\mathcal L_{RL}$ 里的 Reward 也不非得等到末端才给: 如果有靠谱的 verifier 或者 RM, 每一个动作都可以打分.

而一旦每个动作都能打分, Reward 的形态就变了: 它不再只是末端那个低带宽的对错, 也成了逐步给出的稠密信号——形状上已经逼近 Teacher 的信号, 区别只剩校的对象不同: 它校的还是「对不对」, 不是「像不像」.

到这一步, 轮廓已经和现在的蒸馏算法很像了: reward 和 teacher 分工, teacher 在学生的状态上逐步纠正动作, reward 留出超过老师的余地. 后来的 GKD, OPD 走的正是这条路: 数据分布由学生自己 rollout 决定, 教师信号和奖励信号放进同一个目标里联合优化.

那么 古尔丹, RL的代价是什么呢?

## 4. RL 的稀疏奖励与信用分配

### 4.1 学习信号为什么突然稀疏

既然 BC 有这么多麻烦的事情, 而且 DAgger 也能和 RL 结合解决掉两个缺陷, 那为什么不干脆不要 Teacher, 直接做 RL? 那肯定有原因的

RL的 整条轨迹 $\tau=(s_{0},a_{0},s_{1},a_{1},\dots,s_{T})$ 最终拿到奖励 $R(\tau)$, RL 要优化的就是下面这个期望$J(\theta)$

$$
J(\theta)=\mathbb E_{\tau\sim\pi_{\theta}}[R(\tau)]

$$

要优化它, 得先知道 $J$ 对 $\theta$ 的梯度从哪来. 策略梯度定理告诉我们:

$$
\nabla_{\theta} J=\mathbb E[\sum_{t} A_{t}\nabla_{\theta}\log\pi_{\theta}(a_{t}|s_{t})]

$$

每一步动作$a_(t)$对梯度的贡献由 $A_{t}$ 加权, $A_{t}$ 告诉模型这个动作比预期好多少: $A_{t}>0$ 提高概率, $A_{t}<0$ 降低概率.
这意味着学生可以发现专家自己也没想到的策略, 甚至 $\pi_{\theta}>\pi_{E}$, 学生可以超过教师. 这是 RL 相比纯模仿学习最重要的吸引力.

但代价是: **学习信号变得非常稀疏.** 考虑一个 Coding Agent 执行了 300 步, 最后 Tests failed, Reward=0. 这个 Reward 只告诉模型「整体不对」, 却没说哪里不对. 错误可能发生在第 27 步的一次错误架构判断, 后面 273 步只是不断放大它. 那该惩罚 $a_{27}$, $a_{103}$ 还是 $a_{296}$? 这就是 **Credit Assignment(信用分配)** 问题.

面对这个问题, 各家算法的回答很不一样, 值得逐个看.

### 4.2 PPO 用价值网络把信号「摊」回去

PPO它用一个价值网络 $V(s)$ 做 baseline, 再把轨迹末端的奖励按 GAE(广义优势估计) 回传, $A_{t}$ 不直接取最终回报, 而是在「只看一步 TD 残差」和「看完整条轨迹的回报」之间用一个系数 $\lambda$ 插值. 这并没有真正解决信用分配, 只是把这个不可解的问题软化成偏置&方差的权衡: $\lambda$ 小, 每一步的 credit 近似来自局部信号, 方差小但有偏; $\lambda$ 大, credit 接近真实总回报, 无偏但方差爆炸. 300 步的 Coding 任务里, 错误的架构判断发生在第 27 步, GAE 也分不出它和第 296 步的机械执行谁该负责, 它只能让信号「摊得稍微合理一点」.

具体来看, $V(s_{t})$ 是价值网络对「站在状态 $s_{t}$, 之后按当前策略继续走, 期望能拿多少回报」的预测, 用真实回报做监督训出来. GAE 先定义每一步的局部残差

$$
\delta_{t}=r_{t}+\gamma V(s_{t+1})-V(s_{t})

$$

读法是「走完这一步, 情况比预期变好了多少」: 这一步实际奖励 $r_{t}$, 加下一步状态的估值, 减本步状态原来的估值. 如果第 27 步把架构搞坏了, $V$ 会在这里掉下来, $\delta_{27}$ 显著为负; 后面顺着烂摊子走的步骤里 $V(s_{t+1})\approx V(s_{t})$, $\delta\approx 0$, 不被冤枉. 然后每一步的打分是从 $t$ 起所有未来 $\delta$ 的指数衰减和

$$
A_{t}^{\mathrm{GAE}}=\sum_{l=0}^{\infty}(\gamma\lambda)^{l}\delta_{t+l}

$$

$\lambda$ 就是那个旋钮: $\lambda=0$ 时 $A_{t}=\delta_{t}$, 只用一步信息, 方差小但依赖 $V$ 估得准; $\lambda=1$ 时求和望远镜化简成 $R(\tau)-V(s_{t})$, 无偏, 但整条轨迹的成败被平摊到所有步上: $R(\tau)=0$ 时 $A_{t}=-V(s_{t})$, 每一步背一个和自己预期成正比的负分, 没有任何一步特别突出, 方差就是这么来的.

所以 GAE 把责任算到哪一步, 完全看 $V$ 在哪一步掉了下来: $V$ 看出来了, $\delta_{27}$ 为负, 责任集中在第 27 步附近; $V$ 没看出来, $\delta_{27}\approx 0$, 唯一的大残差出现在末端($r_{T}=0$ 对 $V(s_{T})>0$), 向前一摊, 三百步人人有份(连坐是吧, 秦制). **GAE 的归责能力和 $V$ 的识别能力是同一个东西**, 这是PPO只能「摊」不能「解」的根本原因.

式子里的 $r_{t}$ 是任务在第 $t$ 步直接给的奖励. 经典 RL 里环境每步给分(吃一个豆子 $+1$); 但在 LLM 和 Agent 场景里, 绝大多数情况 $r_{t}=0\ (t<T)$, 只有最后一步 $r_{T}$ 是任务结果, tests 全过是 $1$, fail 是 $0$. 也就是说 300 步的 Coding 任务里, 前 299 步的 $\delta_{t}$ 中 $r_{t}$ 全是 0, **中间步骤的打分几乎完全由价值跳变 $\gamma V(s_{t+1})-V(s_{t})$ 决定**, 这就是为什么 $V$ 估得准不准那么要命. 不过RLHF 里有个例外: 有人把 KL 惩罚改造成逐步奖励 $r_{t}=-\beta\log\frac{\pi_{\theta}(a_{t}|s_{t})}{\pi_{\text{ref}}(a_{t}|s_{t})}$, 让「别偏离 reference 太远」变成每步都能感受到的小惩罚, 这是人为 shaping, 环境给不了这个的.

再看 $\delta_{t}$ 怎么影响最终打分. $A_{t}^{\mathrm{GAE}}$ 是从 $t$ 往后所有 $\delta$ 按 $(\gamma\lambda)^{l}$ 衰减的加权和, 所以一个 $\delta$ 的影响是**向前传播、指数衰减**的: 第 27 步 $\delta_{27}$ 很负, 所有 $t\le 27$ 的 $A_{t}$ 里都含有一项 $(\gamma\lambda)^{27-t}\delta_{27}$, 在这个之前, 越靠近第 27 步的步骤背锅越多, 第 27 步之后的动作则完全不受它影响(它们的求和区间在 27 之后). 有效回看窗口大约是 $\frac{1}{1-\gamma\lambda}$ 步: $\gamma\lambda=0.9$ 时约 10 步, $0.95$ 时约 20 步. 最后 $A_{t}$ 进梯度: $A_{t}>0$ 提高 $a_{t}$ 的概率, $A_{t}<0$ 压低. 所以 $\delta_{27}$ 为负的最终效果, 是把「走到第 27 步附近并做出那步架构判断并在窗口内」这一串动作的概率往下压, 压多少由衰减因子决定.

### 4.3 绕开价值网络的 DPO 与 GRPO

OK, 那么 PPO 的效果看起来就极度取决于 $V(s_{t})$ 价值估计网络(当然还有clip的事,这里不细说了), 而$V(s_{t})$又很难保证效果. 那么有没有办法绕过去呢?

**[DPO](https://arxiv.org/abs/2305.18290) .** 输入是一对对的偏好(chosen/rejected)数据, 目标函数退化成对比损失, 直接拉大 $\log\pi_{\theta}(y_{w})-\log\pi_{\theta}(y_{l})$. 没有轨迹, 没有 $A_{t}$, 没有中间步骤, 信用分配不存在了. 好处是简单(效果在ChatBot时代也够用), 坏处是静态偏好对表达不了「第 27 步的架构判断错了」这种结构信息, 也无法消费在线 rollout 数据. 模型学不会走数据里没有覆盖过的路, 只能在自己已有的候选之间排序. 所以 DPO 本质是承认自己解决不了信用分配, 只在单轮偏好这个舒适区里活动.

**[GRPO](https://arxiv.org/abs/2402.03300) .** 大模型场景里价值网络本身难训, 状态是一大堆 token 的 context, $V(s)$ 的定义都很勉强. GRPO 索性砍掉 critic: 同一个 prompt 采样一组 $G$ 条回答, 用组内奖励的均值和方差做归一化, $A=(r-\mathrm{mean}(r_{\mathrm{group}}))/\mathrm{std}(r_{\mathrm{group}})$. 「这条回答比同一批兄弟好多少」不再需要学出来, 是采样直接给出来的. 但这套骨架, 重要性采样比, PPO 式裁剪, 对 reference policy 的 KL 约束, 原封不动来自 PPO.

2025 年上半年, 以R1为首的推理模型带起一波 GXPO 热潮, GRPO 及其各种变体在数学和代码上效果扎实, 成了后训练的默认选择; 同一时间 Agent 工具兴起, 对 Agent 任务的需求越来越大, 人们很快发现 GRPO 在长程任务上完全不够用.

差别在任务形态. 推理模型想「多想想」, 靠长 CoT 就能解决问题, 组内比较的信号足够好; Agentic 模型要「多干干」, 每做一步都在改变后续状态. 一旦进入长程, GRPO 的三个假设会同时失效: ①rollout 要足够多才稳定, 但长轨迹采样贵到采不动; ②子轨迹长度要可比, 但 compaction 切出来的片段长短不齐; ③终端 reward 要能代表整条轨迹, 但 coding 任务里 reward hacking 泛滥, 一条 hack 就能污染整组信号. Agent时代GRPO它的前提不存在了.

所以观察到各家纷纷把 PPO请回来 (其实也不是请回来, 是一直都没走过. 因为即使是数学和代码, 单轮回复长的情况下, GRPO 也都不太行: 在各种 base 上跑是可以的, aligned model 上增量几乎为 0.)

那思考一个问题: 为什么长程任务偏偏需要 PPO 的骨架?

原因有三层.

第一, **长程任务里奖励天然只在末端出现**, 信用分配没法再绕开. 单轮问答的时候 reward 一次就到账, DPO 够用; 但 Coding Agent 跑 300 步最后 tests 给 0/1, 任何方法都必须回答「这个 0 该由哪几步负责」, 而能把末端信号摊回中间 token 的, 只有策略梯度这个框架.

第二, **Agent 的状态空间是模型自己走出来的**, 静态偏好数据覆盖不到, 必须在线 rollout, 而 DPO 吃不了在线数据.

第三, **PPO 的两个特殊性质恰好是长程场景的刚需**: 裁剪保证小步更新, 防稀疏信号把策略更新推崩; KL 约束防 reward hacking, 让策略贴着 reference 走.

所以「把 PPO 请回来」更准确的说法是: **请回了策略梯度这个框架, 只是按大模型的特点重做了优势估计.** DPO 逃避信用分配, GRPO 用采样摊平它, PPO 家族是唯一正面尝试「把末端奖励分回每一步」的路线, 长程 Agent 时代这个问题无法逃避, 只能请老祖出山.

站在Agent时代回头看PPO里面 $V$ 这个老大难又被人怎么尝试解决过. 来探寻一下 RL 的前世今生.挺有意思的

### 4.4 从 REINFORCE 到 GRPO : RL的前世今生

RL的起点是 [REINFORCE](https://link.springer.com/article/10.1007/BF00992696)(1992). 它直接用

$$
\nabla_{\theta} J=\mathbb E\Big[R(\tau)\sum_{t}\nabla_{\theta}\log\pi_{\theta}(a_{t}|s_{t})\Big]

$$

末端总回报原样乘到每一步上, 无偏, 但方差爆炸, 它就是「$\lambda=1$ 且没有 baseline」的极限形态.

「方差爆炸」说的是**梯度估计的方差**. 上面式子里的 $g(\tau)=R(\tau)\sum_{t}\nabla_{\theta}\log\pi_{\theta}(a_{t}|s_{t})$ 是个随机变量: 每采样一条轨迹得到一个 $g$, 理论上 $\mathbb E[g(\tau)]=\nabla_{\theta}J$, 平均方向是对的, 但训练时手里只有一条或几条轨迹, 用的是单次实现, 不是期望(大数定律管不到). 而 $R(\tau)$ 乘在整个求和外面, 它不是由某一步决定的, 是 300 步里每一步的采样结果共同决定的, 第 27 步一个 token 采样不同, 轨迹分叉, $R$ 就从 1 变 0, 两条几乎一样的轨迹可以给出方向相反的梯度. 每一步的 $\nabla\log\pi$ 都被这个噪声巨大的标量放大, $T$ 步求和把波动叠在一起. 实践里, 拿一个 batch 的样本方差 $\frac{1}{B-1}\sum_{i=1}^{B}\|g_{i}-\bar g\|^{2}$ 去量它, 会发现它随轨迹长度暴涨($R$ 的标准差记为 $\sigma_{R}$ 时, 量级大致按 $T^{2}\sigma_{R}^{2}$ 走).

方差大会让单次更新里噪声盖过信号, 策略被随机推来推去; 想压方差只能靠巨量 batch(轨迹平均除 $B$, LLM 里 rollout 太贵)或极小学习率(慢到不可用), loss 曲线抖动, 训练不稳.

**baseline 的全部意义就是降方差不改期望**: 把 $R(\tau)$ 换成 $R(\tau)-V(s_{t})$, 期望不变($\mathbb E[V(s_{t})\nabla_{\theta}\log\pi_{\theta}]=0$), 但减掉了「大家共有的那部分波动」.

Actor-Critic 的分工就此定型: actor 负责选动作, critic 负责打分. 之后 [A3C](https://arxiv.org/abs/1602.01783)(2016) 把 $A_{t}$ 用 $n$-step TD 残差来估, 加一堆 worker 并行采样; [GAE](https://arxiv.org/abs/1506.02438)(2015) 把 $n$-step 推广成指数加权平均, 就是前面的 $\delta$ 衰减求和, 不过这不算是个算法, 应该算个组件

[TRPO](https://arxiv.org/abs/1502.05477)(2015) 提出信赖域: 限制每次更新新旧策略的 KL 不超过一个小量, 在这个范围内最大化优势目标, 理论漂亮但要求解带约束的优化, 实现贵. [PPO](https://arxiv.org/abs/1707.06347)(2017) 把硬约束松弛成 clip: 重要性采样比 $\rho_{t}=\frac{\pi_{\theta}(a_{t}|s_{t})}{\pi_{\theta_{\mathrm{old}}}(a_{t}|s_{t})}$ 跑出 $[1-\epsilon,1+\epsilon]$ 就把目标砍掉, 说穿了就是「TRPO 的信赖域思想, 一阶优化的实现成本」, 从此成为默认选择.
至于这里为什么clip有效,我也不懂.  正在看pieter abbeel的课 听ryan说34节看完能略懂

骨架讲完了, 回到 $V$ . 既然它难训准, 努力自然分成两路: 要么把它弄好, 要么干脆不管它.

**弄好它的一路.** 共享 backbone 加双头: policy 和 value 共用特征提取层, $V$ 白嫖 policy 学到的表征(代价是两个目标的梯度会打架, 后来不少实现又拆开). TD target 代替 MC target: $V$ 的标签不用真实总回报, 而用 $A_{t}^{\mathrm{GAE}}+V_{\mathrm{old}}(s_{t})$ 这种自举目标, 收敛快但旧估计的错误会传染. 工程上还有 value clipping(防某批异常轨迹把 $V$ 更新飞)和回报归一化(稀疏 0/1 奖励下的刚需). 还有一个不对称优势值得用: critic 是训练期的临时工, 推理时只部署 policy, 所以 $V$ 可以放心用更大的容量, 离线在旧数据上多训几轮.

**不管它的一路.** [RLOO](https://arxiv.org/abs/2402.14740) 用同一 prompt 的其余 $k-1$ 条回答的均值当 baseline; [ReMax](https://arxiv.org/abs/2310.10505) 更省, 直接贪心解码一条, 「比贪心好多少」就是优势; GRPO 就是这条路的集大成者, 前面已经讲过. 还有更烧算力的 vine 式做法: 对同一个状态重复采样多次, 用平均回报直接估计该状态的价值, 拿采样换 $V$ 的精度, 长程 Agent 的工作里常这么干. 因为 $V$ 训不准没有银弹, 要么调 $\lambda$ 容忍它, 要么用采样统计量替代它; GRPO 能火, 就是因为在 LLM 场景里「采样替代」成本比「硬训 $V$」低, 而且效果也还行.

整条线串起来: **REINFORCE 给出框架, baseline 引出 critic, GAE 做实优势估计, TRPO 提出限制步长, PPO 把限制做便宜, GRPO 在 LLM 场景砍掉 critic**, 每一步都在回答上一步留下的工程痛点.

### 4.5 低带宽的 Reward 与高带宽的 Teacher

回到 Reward 本身, 它有一个很奇怪的性质: 它直接对应最终目标, 但信息密度很低, 一个 0 可能总结了 300 步复杂轨迹. Teacher 却可以在每一步告诉你: 这里应该 grep, 这里不要继续修改, 这里应该先运行 tests.**Reward 是低带宽但目标对齐, Teacher 是高带宽但可能有偏.** 这是理解 RL 与蒸馏关系最重要的一组矛盾.

「带宽」可以量化地感受一下. 一条 300 步的轨迹, Reward 给出的是一个标量, 0/1 奖励下就是 1 个 bit, tests 过了, 或者没过. 300 步里哪一步对、哪一步错、错的是判断还是执行, 全被压进这一个 bit 里. Teacher 的逐步监督完全是另一个量级: 每一步它给出一个动作(甚至整个词表上的分布), 一个 token 动作的信息量是 $\log_{2}|V|$ 量级, 300 步就是几百倍的差距. 这就是为什么 BC 冷启动那么快、纯 RL 那么烧样本: 不是 Reward 错了, 是它每个训练步提供的信息太少了.

但「低带宽」的另一面是「目标对齐」, Reward 定义的就是任务本身. tests 全过就是全过, 不存在「老师觉得过了」和「真的过了」之间的缝隙; 学生如果找到一条老师没走过但能过的路, Reward 会如实给分. Teacher 的高带宽恰恰缺这个保证: Teacher 教的是它自己的行为, 它的偏好、它的习惯、它没试过的领域, 都会顺着稠密信号灌给学生. 这就是「可能有偏」的三层含义: Teacher 可能本身就不是最优(第 1 节的上限锁死); Teacher 的分布和学生的分布对不上(第 2 节的 distribution shift); 更隐蔽的是, Teacher 的风格和捷径会被学生一并继承, 其中混着对的和错的, 稠密信号自己不区分.

于是两边的缺陷正好互补. Reward 知道方向但说不清路径, Teacher 说清路径但可能指错方向. 只信 Reward, 就是纯 RL, 信用分配的痛苦和样本消耗前面已经算过账; 只信 Teacher, 就是纯模仿, 天花板就是老师本人. 后面第 5 节要讲的 RLHF 和蒸馏, 以及再后面的 OPD, 本质上都是在回答同一个问题:**怎么把高带宽但可能有偏的信号, 和低带宽但目标对齐的信号, 装进同一个训练过程里.**

## 5. RLHF 与蒸馏把 Teacher 请回来

Pure RL 最大的问题不只是「难」, 而是浪费信息. 假设 Teacher 已经知道「这一步最好先检查 tests」, Pure RL 会怎么学? 学生可能要把方案 A, B, C 都失败一遍才试到 D, 然后通过 Reward 慢慢推断 D 比较好. 但 Teacher 本来可以直接告诉你 D.**如果我们已经拥有一个更强的模型, 为什么非要逼学生从零探索 Teacher 已经知道的东西?**

这就是 Teacher 第一次重新被请回来.

### 5.1 RLHF 的 Reward

前面的讨论有个隐含前提: Reward 是现成的. tests 能跑, 输赢能判, Reward 就是程序的输出. 但开放式任务(对话, 写作, 总结)没有一个准确的 verifier, 「回答得好不好」没法直接定义成函数. **没有 verifier, Reward 自己也需要训一个模型出来.** RLHF 的办法是 Reward Model: 让人对模型的多个回答排序, 用这些偏好数据训一个打分器, 再拿它当 Reward 去跑 PPO.

注意这意味着 Reward 本身也变成了一个学出来的模型, 它同样有偏: 偏好数据覆盖不到的地方它在瞎猜, 而 PPO 恰恰擅长找到这些瞎猜的区域刷分(reward hacking). 所以 RLHF 的结构其实是「两个有偏的信号互相兜底」: RM 给方向, $\pi_{\text{ref}}$ 拉住缰绳.

这里值得停一下, 把 RLHF 和第 4 节两家的关系说清, 因为它们看起来像是有道理的, DPO 和 GRPO 本来就是从这套 pipeline 里拆出来的. 三家用的是**同一份偏好/打分数据, 区别在于拿它干什么**:

- RLHF 拿偏好训一个独立的 RM, 再让 RM 给在线 rollout 打分, 跑完整 PPO(有 RM, 有采样, 有 credit assignment);
- DPO 不训 RM, 用同一批偏好对直接做对比损失, 把「训 RM + 跑 RL」数学上塌缩成一步离线监督(没有 reward 模型, 没有 rollout, 没有 $A_{t}$);
- GRPO 反过来, 保留在线 rollout 和 PPO 骨架, 但打分可以绕开 RM(verifier, tests), 优势用组内比较而不是 critic.

说白了: **DPO 砍掉了 RLHF 的 RM 和在线采样, GRPO 砍掉了 RLHF 的 critic, 两家各自是 RLHF 的一半.**

而且 RLHF 从一开始就不是纯 RL. 经典 Pipeline 通常先有 SFT, 先模仿高质量 Demonstration, 本质就是 Behavior Cloning, 然后才进入 Reward 优化. RL 阶段还经常存在 Reference Policy $\pi_{\text{ref}}$, 用 $D_{\mathrm{KL}}(\pi_{\theta}\|\pi_{\text{ref}})$ 约束策略不要跑得太远. KL 约束在这里不是可有可无的正则, 是防止策略冲到 RM 分布外的安全带. 所以现代 LLM 后训练从来没有真正彻底抛弃 Imitation.

### 5.2 蒸馏: 从硬标签走向分布

Knowledge Distillation 又带来了更强的 Teacher 信号. 普通 SFT 里, Teacher 只告诉你正确 Token 是哪个($y=A$); 而一个完整 Teacher Model 可以告诉你整个分布 $q(a|s)$: A: 0.60, B: 0.25, C: 0.10, D: 0.05. 这比「正确答案=A」信息量大得多, **Learn from distributions, not only labels**. Hinton 当年把分布里这些非答案类别的相对概率叫做 dark knowledge: 「A 对, 但 B 也沾边, C 和 D 明显不对」这层信息, 硬标签里完全没有, **而它恰好是泛化能力的重要来源**, 学生学到的不光是「这个答案是对的」, 而是「这个是对的,这个是错的」.

学分布就是直接优化两个分布之间的 divergence. 比如 Forward KL:

$$
D_{\mathrm{KL}}(q\|\pi_{\theta})=\sum_{a} q(a|s)\log\frac{q(a|s)}{\pi_{\theta}(a|s)}

$$

因为 $q$ 是固定的 Teacher, 对学生来说其梯度等价于最小化

$$
\mathcal L_{\mathrm{KD}}=-\sum_{a} q(a|s)\log\pi_{\theta}(a|s)

$$

也就是 Teacher-weighted Cross Entropy: 把硬标签交叉熵里的 one-hot 换成整个软分布, 每个动作按 Teacher 的概率加权. 它使用整个 vocabulary distribution, 在同一个 state 上告诉你很多动作的相对偏好, 是一种**低方差, 稠密的分布级信号**.

和 RL 一样, 蒸馏这条线也是一路演化过来的,起点是 [KD](https://arxiv.org/abs/1503.02531)(Hinton 2015). 它的对象还不是 LLM, 是图像分类: 用带温度 $T$ 的 softmax 把 Teacher 的 logits 软化

$$
q_{i}=\frac{\exp(z_{i}/T)}{\sum_{j}\exp(z_{j}/T)}

$$

$T$ 调大, 分布变平, 但各类别之间的相对次序和比例关系保留, 第二名比第三名高多少, 这个结构不被抹掉, 只是变得「可读」了. 让学生同时拟合硬标签和软分布, 就能把一个大模型(或模型集成)压进一个小模型. 核心贡献就是前面说的 dark knowledge, 软标签里「各类别之间的相对远近」是硬标签完全没有的监督.

[SeqKD](https://arxiv.org/abs/1606.07947)(Kim & Rush 2016) 把蒸馏搬进 NLP 的序列生成. 它发现逐 token 对齐分布太贵, 干脆让 Teacher 直接生成一批文本, 学生拿这批文本当训练集做普通 SFT, sequence-level KD. 注意这其实就是「在 Teacher 的样本上做 BC」, 状态分布完全是 Teacher 的, 便宜但把第 2 节的 distribution shift 问题原样继承了.

[MiniLLM](https://arxiv.org/abs/2306.08543)(2023) 瞄准的是散度方向. 经典 KD 用 forward KL $D_{\mathrm{KL}}(q\|\pi_{\theta})$, 它是 mode-covering 的: Teacher 分布里有的模式, 学生都得覆盖, 因为只要 $q(a|s)>0$ 而学生敢让 $\pi_{\theta}(a|s)\to 0$, $\log\frac{q}{\pi_{\theta}}$ 就趋于无穷, 损失爆炸. 可 Teacher 是大模型, 分布在海量 token 上都有小尾巴, 容量小的学生没法精确拟合每条尾巴, 只能摊薄: 好的学个七成像, 烂的也分到百分之几. 训练时看不出来, 损失是期望, 平均下来挺低; 生成时就露馅了, 因为生成是采样不是平均: 每步 2% 概率抽到烂 token, 300 步里至少抽中一次的概率是 $1-0.98^{300}\approx 99.8\%$, 抽中一次, 后面就顺着烂掉的上下文写下去.

MiniLLM 反过来用 reverse KL:

$$
D_{\mathrm{KL}}(\pi_{\theta}\|q)=\sum_{a}\pi_{\theta}(a|s)\log\frac{\pi_{\theta}(a|s)}{q(a|s)}

$$

求和号前面的分布换成了学生自己, 奖惩就反过来: 学生压了概率的地方必须是好地方($\pi_{\theta}$ 大而 $q$ 小, $\log\frac{\pi_{\theta}}{q}$ 是大正数, 重罚); 学生没覆盖的地方零惩罚($\pi_{\theta}\approx 0$ 的区域, 无论 $q$ 多大都不计入). 于是容量有限的学生自然挑 Teacher 概率最高的模式学像, 放弃学不动的长尾, 这就是 mode-seeking, 生成时概率集中在好区域, 采样自然稳. 一句话: **forward KL 怕漏(漏了罚无穷大), reverse KL 怕错(错了罚大正数); 怕漏的全铺上, 怕错的挑好的做.**

代价是期望要对学生自己的采样求, 不能像 forward KL 那样直接写成加权的监督损失, 梯度要借策略梯度来估(把学生采样当 rollout, 把 $\log q-\log\pi_{\theta}$ 当逐步奖励). 蒸馏和 RL 的骨架在这里第一次握手.

[GKD](https://arxiv.org/abs/2306.13649)(2023) 再进一步, 直接问「散度在哪个分布上算」: 不一定在 Teacher 的数据上, 可以在学生自己采样出来的序列上算 divergence(它用 JSD 这类对称散度, forward/reverse KL 是两个特例). 学生 rollout, 教师打分, 在学生的状态上纠正学生, 听到这个配方应该很耳熟了, 它就是 DAgger 的分布版, 也是打开 OPD 大门的钥匙.

回头看, 每一步都在拆掉一个前提: KD 拆掉「硬标签够用」, SeqKD 拆掉「必须逐 token 对齐」, MiniLLM 拆掉「散度方向无所谓」, GKD 拆掉「必须在 Teacher 的数据上算」. 拆完, 离 OPD 只剩一层窗户纸.

到这里, RLHF 和蒸馏各出了一半的答案: RLHF 证明了「RL 骨架 + 学出来的信号源」可行, 蒸馏证明了「分布级监督」信息密度远超硬标签. 但两者都还有一个共同的问题: 这些信号是在**谁的轨迹**上算的? RM 打分的文本来自旧策略, 蒸馏的状态来自 Teacher 或静态数据集, 都不是学生当前真正会走到的状态. 怎么解决, 那就是第 6 节的事了.

## 6. On-Policy Distillation, 学生自己走, 教师在那里教

传统蒸馏又重新遇到了 Behavior Cloning 的老问题. 假设 Teacher rollout 出轨迹 $\tau_{T}$, 学生只在 Teacher trajectory 上学习($s\sim d_{q}$). 可学生真正 rollout 时访问的是 $s\sim d_{\pi_{\theta}}$, 而 $d_{q}\neq d_{\pi_{\theta}}$. Distribution Shift 又回来了.

于是非常自然的想法再次出现: 不要只让 Teacher 在自己的轨迹上教, 让学生自己 rollout.**这就是 OPD 最核心的结构**: 学生 $\pi_{\theta}$ 先自己和环境交互($s_{t}\sim d_{\pi_{\theta}}$), 然后在学生真正遇到的 $s_{t}$ 上调用 Teacher $q(\cdot|s_{t})$, 让教师在学生真实的历史上给反馈.
还是 Dagger那一套. 它同时保留了两种东西: RL 的 on-policy 状态覆盖(学生在自己会遇到的状态上被纠正), 和蒸馏的稠密分布信号(教师在每个动作上给出方向).

结构定了, 下一个问题是: 学生 rollout 到 $s_{t}$, Teacher 给出 $q(\cdot|s_{t})$, 接下来怎么训练学生? 大体有两种思路.

最直接的方法是把 Teacher 在学生状态上的整个分布当监督目标, 最小化

$$
\mathcal L_{\mathrm{KD}}=\mathbb E_{s_{t}\sim d_{\pi_{\theta}}}\big[D_{\mathrm{KL}}\big(q(\cdot|s_{t})\,\|\,\pi_{\theta}(\cdot|s_{t})\big)\big]

$$

和经典 KD 的唯一区别在期望下面的分布: 状态 $s_{t}$ 来自学生自己的 rollout, 不再来自 Teacher 或静态数据集. 梯度依然是 Teacher-weighted Cross Entropy, 只是现在每一个训练状态都是学生真正会走到的, DAgger 换分布的那一步, 在这里以「换散度的计算地点」的形式完成.

这条路线最大的优势是**稠密和方差低**: 一次 Teacher forward 给出整个 vocabulary 的分布, 每个 token 都贡献梯度, 不依赖任何采样结果; 学生学到的不是一个动作「好不好」, 而是所有动作以及好坏程度. 散度本身也有得选: GKD 用的 JSD 之外, forward KL, reverse KL 都可以插进来, 第 5 节讲的 mode-covering / mode-seeking 的取舍在 on-policy 语境下依然成立. 代价也明显: **损失里只有 Teacher 信号, 没有任务信号**, 学生的天花板仍然由 Teacher 决定; 而且 Teacher 每步都要全词表打分, 大词表长序列下计算量不小. 这是典型的 GKD / Direct Distillation 思想: **Teacher distribution 本身直接进入 Loss.**

这条路线上的算法第 5 节都见过: KD, SeqKD 是离线端的祖师爷, MiniLLM 和 GKD 分别拆掉了散度方向和计算地点两个前提, 把它们的目标函数搬到学生的 rollout 上算, 就是本节这个式子, 不需要再发明新东西. 值得单提一句的是 [DistiLLM](https://arxiv.org/abs/2402.03898), 它用 skew KL 稳住大词表上的蒸馏目标, 是一个重要补丁. MiniLLM 的目标函数(reverse KL)站在路线一这一侧, 估计梯度的办法却借了策略梯度, 一只脚踩进了路线二. 想弄清两条路线到底什么关系, 它就是最现成的例子.

另一条路线不直接最小化完整 KL, 而是在学生自己 sample 出来的动作 $a_{t}\sim\pi_{\theta}(\cdot|s_{t})$ 上计算一个 Teacher-derived signal, 例如

$$
A_{t}^{T}\propto\log q(a_{t}|s_{t})-\log\pi_{\theta}(a_{t}|s_{t})

$$

如果 $q(a_{t}|s_{t})>\pi_{\theta}(a_{t}|s_{t})$, 说明 Teacher 比 Student 更喜欢这个动作, $A_{t}^{T}>0$ 应该提高它的概率; 反之则降低. 然后用类似 Policy Gradient 的形式:

$$
\mathcal L_{\text{OPD-PG}}=-\mathbb E\left[\operatorname{sg}(A_{t}^{T})\log \pi_{\theta}(a_{t}|s_{t})\right]

$$

其中 $\operatorname{sg}$ 表示 Stop Gradient: $A_{t}^{T}$ 只当权重, 不回传梯度, 梯度全部走 $\log\pi_{\theta}$ 那一项. 也就是说, 把 Teacher 与 Student 的差异解释成一个类似 Advantage 的学习信号. 眼熟是应该的: 这正是第 5 节 MiniLLM 里「reverse KL 的梯度要借策略梯度来估」的同一个构造, reverse KL 对学生采样求期望, score-function 估计出来, 逐项就是 $(\log q-\log\pi_{\theta})\cdot\nabla_{\theta}\log\pi_{\theta}$ 的形状. **PG-style OPD 本质上就是把 reverse-KL 蒸馏写成了策略梯度的样子.**

GKD 和 PG-OPD 两者都有 Teacher, 也都可以 $s\sim d_{\pi_{\theta}}$ 做 On-Policy. 区别在优化形式: Direct / GKD-style 直接优化 $D(q,\pi_{\theta})$, 天然可以利用 full distribution information; PG-style OPD 则是在 sampled action 上产生 $A^{T}(s,a)$, 再乘 $\nabla_{\theta}\log\pi_{\theta}(a|s)$.**它们使用同一个 Teacher, 但把 Teacher 信息注入 Student 优化的方式不同.**

为什么会有人愿意用 PG 风格, 而不是全部做 GKD? Direct Distillation 信息量很有吸引力: 一次 Teacher Forward 可以提供整个 vocabulary 的信息, 而 sample-based PG 往往只真正更新 $a_{t}$ 附近的 sampled signal, 所以 GKD 可以更 dense, 方差更低. 但 PG 形式有一个重要的工程和算法吸引力: **它和 RL 已经拥有相同的 Policy Gradient 接口.** $A_{t}^{T}$ 和 RL 的 $A_{t}$ 在式子里占同一个位置, 这意味着 PPO 的 clip, KL 约束, GAE 这些东西可以原样搬过来; 更重要的是, 同一个接口意味着 Teacher 信号和 Reward 信号可以写进**同一个**损失, 这就是下一节的开头.

蒸馏的要点是**能拿到多少教师信息**, 条件优越时能做什么算法, 缺一个条件就得发明一个新算法, 再缺一个又是一批:

```text
蒸馏(教师信号 → 学生)
│
├── off-policy: KD, SeqKD, SFT(第 5 节)
│
└── on-policy: OPD(本节)
    │
    ├── 白盒: 拿得到教师的 token 分布
    │   ├── GKD, MiniLLM, 多教师 MOPD
    │   └── GOPD / ExOPD(恒等式与奖励外推)
    │
    ├── 缺外部教师 → 自蒸馏(教师 = 知道更多的自己)
    │   ├── OPSD: 用答案 hint y*
    │   ├── SDFT: 用示范 c(前瞻)
    │   ├── SDPO: 用反馈 f(回顾)
    │   └── π-Distill: 用特权信息(训练期限定)
    │
    └── 缺 token 概率 → 黑盒蒸馏(教师只给文本)
        ├── GAD: 训判别器当奖励
        └── Rubric OPD: 先写评分标准, 再逐项打分
```

注意两个「缺」的性质不同. 缺外部教师, 缺的只是更强的模型, 自己模型的 token 概率照样拿得到, 所以自蒸馏仍然做白盒式的分布匹配; 缺 token 概率(教师是闭源 API, 或 tokenizer 对不齐), 分布匹配本身就不成立了, 只能把教师的文本指导折算成回答级奖励, 退回 RL 的接口. 条件每退化一格, 算法就换一个形态, 但「学生 rollout, 教师打分」的骨架始终不变.

### 6.1 朴素 OPD 的基本配方

先把最朴素的 OPD 写出来, 后面的变体都是在它上面改

1. **学生 rollout**: 对题目 $x$, 学生 $\pi_{\theta}$ 自己生成回答 $y$.
2. **教师打分**: 固定教师 $q$, 沿学生回答的每个前缀 $s_{t}=(x,y_{<t})$, 计算教师对下一 token 的分布 $q(\cdot|s_{t})$. 教师不重新生成, 只做前向评分.
3. **逐 token 对齐**: 在每个前缀上最小化师生的 reverse KL

$$
\mathcal L_{\mathrm{OPD}}(\theta)=\sum_{t} D_{\mathrm{KL}}\big(\pi_{\theta}(\cdot|s_{t})\,\|\,q(\cdot|s_{t})\big)

$$

梯度只走学生那一侧, 教师冻结.

和第 5 节的离线蒸馏比, 唯一的改动在第 1 步: 训练状态来自学生自己的生成, 不是教师的样本——学生在哪里犯错, 教师就在哪里打分. 和 RL 比, 改动在信号: 不再等末端那个标量奖励, 每个前缀都拿到整个词表的分布, 这是稠密监督. 所以朴素 OPD 的位置可以很精确地说: **采样方式学 RL(on-policy), 监督信号学蒸馏(分布对齐).**

它便宜得相当夸张, 有公开数字. Qwen3 报告里, 从同一个做完 off-policy 蒸馏的 Qwen3-8B 出发, 继续用 RL 训数学代码, AIME'24/25, LiveCodeBench 分别是 67.6 / 55.5 / 52.9, 追加 17920 GPU 小时; 改做 OPD, 三项是 74.4 / 65.5 / 60.3, 只追加 1800 GPU 小时.**十分之一的算力, 更高的分数.** .

### 6.2 GOPD, OPD 与 RL 的恒等式

**① OPD 是密集 KL 约束 RL 的特例.**

GOPD(Generalized OPD) 把 OPD 的 reverse KL 目标展开, 引入一个任意参考模型 $\pi_{\text{ref}}$ 做恒等变换:

$$
\mathcal J_{\mathrm{OPD}}(\theta)=\min_{\theta}\; \mathbb E_{y\sim\pi_{\theta}}\big[\log\pi_{\theta}(y|x)-\log\pi^{*}(y|x)\big]=\max_{\theta}\; \mathbb E_{y\sim\pi_{\theta}}\Big[\log\frac{\pi^{*}(y|x)}{\pi_{\text{ref}}(y|x)}-D_{\mathrm{KL}}(\pi_{\theta}\|\pi_{\text{ref}})\Big]

$$

等号右边正是 RLHF 式「奖励 + KL 约束」的形状, 只不过奖励是隐式的: $r(x,y)=\log\frac{\pi^{*}(y|x)}{\pi_{\text{ref}}(y|x)}$, 由教师分布和参考分布的比值给出. 换句话说, **OPD 是密集 KL 约束 RL 的特例**, 即蒸馏和 RL 是同一个目标的两种写法, 路线二和 RL 同构.

等号右边奖励项和 KL 项的系数恰好是 1:1, 这是恒等变换出来的形状. 把奖励项乘上 $\lambda>1$, 目标依然合法, 这就是**奖励外推(ExOPD)**: 学生被允许越过教师的能力边界. 理论上, 多教师场景下各领域 RL 专家当教师, 融合出来的学生可以在所有领域都优于对应的领域教师——但这只是理论上. 真把几个领域专家混着蒸, 各领域的奖励方向并不正交, 梯度互相抵消, 表现出来就是按下葫芦起来瓢: 学了代码忘了数学, 学了数学忘了代码. 这是多教师融合的核心障碍, 要留给 MOPD 那套专门的机制去解决, 不是 ExOPD 一个 $\lambda$ 能搞定的.

$\pi_{\text{ref}}$ 是推导时「加一项 $\log\pi_{\text{ref}}$ 再减一项」凭空引入的, 取哪个模型都行, 不限于学生的初始化. 强师弱生时, 用教师的预训练基座当 $\pi_{\text{ref}}$(**奖励修正**), 隐式奖励的零点更准, 蒸馏效果更好.

把 $\lambda$ 引入后, 这个目标还能像 DPO 一样写出解析解. 最优策略是 $\pi_{\text{ref}}$ 与 $\pi^{*}$ 之间的几何插值

$$
\pi_{\lambda}(y|x)\propto\pi_{\text{ref}}(y|x)\Big(\frac{\pi^{*}(y|x)}{\pi_{\text{ref}}(y|x)}\Big)^{\lambda}

$$

$\lambda=1$ 收敛到教师分布本身(就是原始 OPD); $\lambda>1$ 是外推, 直观上, 学生一边被拉向教师, 一边被额外推离参考模型, 合力指向教师分布之外的区域. 这也是为什么 $\pi_{\text{ref}}$ 最好选 RL 之前的基座: 「远离基座」的方向恰好是 RL 把教师变强的方向.

### 6.3 OPSD 与 SDPO, 让「看到答案的自己」当教师

**① 同一个模型换不同上下文前向两遍.**

路线二里最巧的一支连外部教师都不要. 共同骨架是: 教师和学生是**同一个模型**, 只是前向两遍(真正的自蒸馏), 学生只看问题 $x$, 教师在 prompt 里多看一份特权信息, 再用 KL 把学生向教师对齐, 教师端 stop gradient. 各家的差别在**那份信息从哪来**: OPSD 用的是现成的参考答案(数据集里本来就有题目和解法), 要回答的问题是「怎么把这些静态答案变成 on-policy 信号」; SDPO 用的是学生自己尝试出来的东西(同题的成功样本, 或环境的报错反馈), 要回答的是第 4 节那个信用分配. 信息来源不同, 配方和适用场景就不同.

**② OPSD 用现成的参考答案.**

学生只看题目, 教师额外看到标准答案或参考推理, 沿同一条学生回答给指导. 记特权信息为 $c$, 损失就是逐 token 的

$$
\mathcal L_{\mathrm{OPSD}}(\theta)=\sum_{t} D_{\mathrm{KL}}\Big(\pi_{\theta}(\cdot\mid x,y_{<t})\;\Big\|\;\operatorname{sg}\big[\pi_{\theta}(\cdot|x,c,y_{<t})\big]\Big)

$$

同一个 $\pi_{\theta}$ 出现在两边, 区别只在条件里有没有 $c$; $\operatorname{sg}$ 冻住教师那一侧, 梯度只推学生. 也可以把这个对齐写成路线二的标准接口: 教师优势

$$
A_{t}^{T}=\operatorname{sg}\big[\log\pi_{\theta}(y_{t}|x,c,y_{<t})-\log\pi_{\theta}(y_{t}|x,y_{<t})\big]

$$

$\log$ 比的正负就是「掌握了更多信息的自己, 是否 agree 学生的这个 token」, agree 就抬, disagree 就压, 逐 token 生效. 相当于泄露答案, 但不直接抄, 而是通过分布对齐「间接」引入信息; 部署时只用学生那半, 特权信息不出现在推理期.

具体怎么构造这个「更有信息的自己」? 以 Self-Distilled Reasoner 为例: 先用模型(或一个额外的采样器)生成参考解 $y^{*}$, 然后把 $y^{*}$ 硬编码进教师的 prompt, 教师前向时看得见答案, 学生前向时看不见. 两遍前向之后做一次 KL 对齐即可, 没有任何新模块. 同一思路换个叙事角度就是推理压缩: 教师看了答案之后给出的推理路径更短更直, 学生向它对齐, 学到的思维链自然变精简.

**③ SDFT 用示范做前瞻.**

**SDFT(Self-Distillation Fine-Tuning, MIT)**. 它要解决的问题是持续学习, 新任务来了, 直接 SFT 会灾难性遗忘. SDFT 的做法是给模型看专家示范(demonstration), 用 ICL 把「看了示范的自己」变成自我教师, 再把教师分布蒸馏回没看示范的自己: 一份 offline 的示例, 就这样被转成了 on-policy 的训练信号. 因为学习的对象是自己的分布在示范条件下产生的修正, 而不是硬抄示范文本, 旧能力的保留明显好于直接 SFT. Rethinking OPD 里记了两个值得带走的细节: 一是 SDFT 实践中 **forward KL 反而效果更好**(尽管它的理论分析用的是 reverse KL, 散度方向的最优选择并不总跟着理论直觉走); 二是教师日程的权衡在它身上表现得最典型: 教师冻结, 稳定但弱; 教师直接用当前学生, 强但不稳; EMA 居中, 稳定与适应各取一半. 把它和 SDPO 放在一起看, 对仗很工整: **SDFT 是前瞻, 用 ICL 模仿正确的示例; SDPO 是回顾, 用 ICL 反思错误的反馈.**

**④ SDPO 用反馈做回顾.**

SDPO 把同一招对准了信用分配. 代码和数学任务里, 环境返回的不止 0/1: 编译报错, 测试日志, 部分通过的用例, 这些富文本反馈(rich feedback)解释了**为什么**失败, 而 GRPO 把它们全扔掉, 只留一个标量. SDPO 的完整流程是: 对问题 $x$ 从当前策略采样 $G$ 个回答, 全部提交环境拿到反馈 $\{f_{i}\}$(组内有成功样本时, 成功样本本身也可以当参考答案); 然后对每个回答构建教师上下文「问题 + 回答 + 反馈」, 分别算教师和学生对**同一条原始路径**的 logits, 逐 token 对齐:

$$
\mathcal L_{\mathrm{SDPO}}(\theta)=\sum_{t} D_{\mathrm{KL}}\Big(\pi_{\theta}(\cdot|x,y_{<t})\;\Big\|\;\operatorname{sg}\big[\pi_{\theta}(\cdot|x,f,y_{<t})\big]\Big)

$$

它和 GRPO 的差别写在优势函数里最清楚. GRPO 的优势在同一条序列的所有 token 上是同一个常数:

$$
A_{i,t}^{\mathrm{GRPO}}=\frac{r_{i}-\mathrm{mean}\{r_{j}\}}{\sigma}

$$

全组共享一个标量, 第 27 步的架构错误和第 296 步的机械执行拿一模一样的分. SDPO 的优势是 token 级的:

$$
A_{i,t}^{\mathrm{SDPO}}(\hat y_{t})=\log\frac{\pi_{\theta}(\hat y_{t}|x,f_{i},y_{<t})}{\pi_{\theta}(\hat y_{t}|x,y_{<t})}

$$

教师看到反馈后觉得该抬的 token 优势为正, 该压的为负, 信用分配被折算成两个条件分布在每个位置上的 log 比. 把它代回梯度, 得到的就是一个加权的 logit 级策略梯度:

$$
\nabla_{\theta}\mathcal L_{\mathrm{SDPO}}=\mathbb E_{y\sim\pi_{\theta}}\Big[\sum_{t}\sum_{\hat y_{t}\in V}\nabla_{\theta}\log\pi_{\theta}(\hat y_{t}|x,y_{<t})\cdot\log\frac{\pi_{\theta}(\hat y_{t}|x,y_{<t})}{\pi_{\theta}(\hat y_{t}|x,f,y_{<t})}\Big]

$$

注意这个梯度和路线一的 Distribution Matching 不同: 求和跑遍整个词表, 但每个 token 的权重是它自己的 log 比, 不只是 Teacher 的概率, 稠密, 又带着 PG 的接口.

工程上还有两个关键细节, 缺了就跑不稳. 一是**教师正则化**: 教师和学生共享参数, 学生一直更新, 教师跟着飘就会训练发散(和 RL 里 target network 移动过快一个道理). SDPO 用 EMA 教师($\theta'\leftarrow(1-\alpha)\theta'+\alpha\theta$), 论文附录证明 EMA 隐式实现了一个信任域约束, 实验里对稳定性是刚需. 二是 **Top-K 蒸馏**: 不在全部 $|V|$ 个 token 上算 KL, 只在学生概率最高的 $K$ 个($K=20$ 或 $100$)上算, 显存和算力都省下一个量级, 梯度信息损失很小. 成本账算完很友好: 教师那一次前向是并行的 prefill, 不生成新 token, 比采样的自回归便宜得多.

实验结果支撑这个设计. LiveCodeBench v6 上, SDPO 把 Qwen3-8B 的 Pass@1 从 base 的 27.9% 拉到 48.8%, GRPO 是 41.2%, 而且只用 1/4 的生成次数就达到 GRPO 的最终性能. 没有富文本反馈的任务(科学问答)里, 它退而求其次拿组内成功样本当反馈, Chemistry 上 70.1% 对 GRPO 的 60.0%. 两个值得记住的边界: 收益和基座能力正相关(0.6B 小模型上提升有限, 8B 上巨大, 自我教师的准确性依赖模型自己的 ICL 能力); SDPO 训出的模型回复长度平均只有 GRPO 的 1/3, 因为稠密信号不需要靠拉长思维链去「试探」奖励, 顺带压制了凑长度的 reward hacking.

这支方法换个角度也回答了第 4 节的老问题. 当时说 reward 只有 1 bit, 信用分配无解; SDPO 的做法是承认标量 reward 信息不够, 但不走「训一个更好的 $V$」的路, 而是把环境的文本反馈通过 ICL 转成教师信号, **信息一直在那里, 缺的是把它折成梯度的通道**, 自蒸馏就是这个通道.

最后把三个算法摆在一起, 免得看完机制还是混. 三者的骨架完全一样(同一模型, 教师端 stopgrad), 但训练过程有两个真正的区别点.

第一个区别: **教师当评委还是当作者**. OPSD 和 SDPO 里, 轨迹是学生自己写的, 教师只沿这条轨迹逐 token 打分, 不生成任何新内容; SDFT 里正相反, 是教师分支先看着示范自己写一条回答 $y_{c}$, 学生再在看不到示范的条件下去学这条 $y_{c}$. 用一句大白话: **OPSD 和 SDPO 是改自己的作业, SDFT 是抄自己打过的草稿.** 这也解释了 SDFT 为什么遗忘小: 学生学的不是示范原文, 而是「自己在看过示范后能说出的话」, 内容本来就在它的能力范围内.

第二个分区别: **信息什么时候产生**. OPSD 的参考答案, SDFT 的示范, 都是作答之前就有的; SDPO 的反馈是作答之后才出现的——跑完环境才知道错在哪, 所以它能回答「这一步为什么错」, 这是前两个算法给不了的.


|      | 教师多看的 $c$          | 教师的角色                     | 信息什么时候存在 |
| ------ | ------------------------- | -------------------------------- | ------------------ |
| OPSD | 题目的参考答案          | 评委(给学生的轨迹打分)         | 作答之前         |
| SDFT | 专家示范示例            | 作者(自己生成一条, 学生照着学) | 作答之前         |
| SDPO | 环境反馈 / 同组成功样本 | 评委(重评学生的轨迹)           | 作答之后         |

总结起来就是: **OPSD 看答案, SDFT 看示范, SDPO 看反馈; OPSD 与 SDPO 改作业, SDFT 抄草稿; 前两个的信息先于作答, SDPO 的信息作答后才有.**

### 6.4 $\pi$-Distill, 特权信息与非对称蒸馏

$\pi$-Distill(Penaloza et al., 2026) 处理的是「教师知道得比学生多」的非对称场面. 数学题的 verified reasoning trace, 代码任务的编译错误, Agent 的 tool trace, 这些信息训练期拿得到, 推理期不存在, 白放着不用是浪费. $\pi$-Distill 的做法和 OPSD 一样是**同一个模型前向两遍**: 教师是看到特权信息的自己(PI-conditioned), 学生是没有特权信息的自己; 蒸馏只在训练期利用这个信息差, 让特权信息只影响教师那一侧, 学生学到的仍然是「没有特权信息时该怎么做」. 所以它不是 OPSD 的外部教师版, 两家是同一个「特权上下文自蒸馏」家族.

这篇工作同时给出了一个很有解释力的理论框架. 从 RL-as-inference 的角度看, 理想策略是一个 reward-tilted 分布

$$
\pi^{*}_{\mathrm{tilted}}(y|x)\propto\pi_{T}(y|x)\exp\big(R(y,x)/\beta\big)

$$

意思是: 在教师原有的概率上, 再给每条输出乘一个 $e^{R/\beta}$ 的奖励权重, 高奖励的输出被放大, 低奖励的被压小. 为什么要多这一步? 得先说清 mode 是什么. **mode 是教师分布里的一个「峰」, 一类反复出现的行为模式**. 比如一个数学老师解某类题: 60% 的时候是标准解法, 正确; 30% 的时候犯同一个习惯性错误, 比如总漏掉定义域检查; 剩下 10% 是各种杂乱输出. 注意那个 30%: 习惯性错误因为出现得频繁, 自己也堆成了一个峰.

纯 reverse KL 的隐患就藏在这里. mode-seeking 允许学生只挑一个 mode 学像就交差(放弃其他 mode 不受罚), 而它挑的是**最容易拟合**的那个——概率质量大, 形式刻板的那类输出. 最容易不等于最高奖励: 如果「习惯性错误」这个 mode 足够规整, 学生完全可能把老师的错题习惯学得原汁原味, 蒸馏 loss 很漂亮, 任务表现一塌糊涂. reward-tilted 修的就是这个: 按奖励给各个 mode 重新加权, 让「标准解法」的峰压过「习惯性错误」的峰, 学生再去 mode-seeking, 挑中的就是高奖励的那个. 它把「往高奖励区域推」和「不偏离教师」放进同一个目标, 是理解 $\pi$-Distill, G-OPD 以及 OPD+ORM 组合的统一视角.

后续工作还暴露了特权蒸馏的另一个坑: privileged context 会**全局**改变模型行为, 不只改变目标 token. 给教师塞进答案, 它的语气, 推理风格, 甚至无关位置的概率分布都会跟着变——把这些也蒸给学生, 就是在教「看到答案的人怎么说话」, 部署时学生没有答案, 全是用不上的习惯. EDGE-OPD 的对策是 evidence masking: 只在特权信息确实支撑当前 token 预测的位置计算 KL loss, 其他位置让学生自由采样, 再配上 guided rollout 保证学生能覆盖特权相关的区域. 也就是说, 「教师多知道一点」不等于「教师处处都对」, 蒸馏的粒度要跟着证据走.

### 6.5 黑盒蒸馏, 拿不到教师概率怎么办

前面所有方法都有一个隐含前提: 能拿到教师的 token 概率, 自己的模型当然可以, 白盒教师也行. 但很多时候这个前提不成立: 教师是闭源 API 只返回文本, 或者师生 tokenizer 对不齐, logprob 无从比较. 这时分布匹配本身就不成立了, 只能退一格: **学生照样自己 rollout(on-policy 保住), 但教师的文本指导被折算成回答级奖励, 用 RL 更新学生**. 用教师回答做 SFT 也算黑盒蒸馏, 但它沿教师答案学, 不在此列; 这里讲两个保住 on-policy 的做法.

**① [GAD](https://arxiv.org/abs/2511.10643) 把评分规则学进一个判别器.** 教师只提供参考文本, 另训一个判别器 $D_{\phi}$(可以用学生权重初始化, 加一个评分头): 输入题目 $x$ 和完整回答 $y$, 输出标量分数. 训练是交替的, 学生生成一批回答, 固定判别器, 拿它的分数当 reward 跑 GRPO 更新学生; 再把这批学生回答和同题教师回答配对, 按「教师回答应得更高分」的标签更新判别器, 用 Bradley-Terry 成对损失:

$$
\mathcal L_{D}=-\log\sigma\big(D_{\phi}(x,y^{T})-D_{\phi}(x,y^{S})\big)

$$

判别器与学生的目标相反: 判别器努力让教师回答得分更高, 学生努力让自己拿高分, 对抗结构就在这里. 注意奖励只是 $D_{\phi}$ 的分数, 判别器损失并不反传穿过生成过程. 代价是要同时养两个模型, 而且「来自老师」只是训练标签, 不保证每对里老师都更好; 从学生的更新方式看, GAD 本质仍是 RL, **判别器分数涨不等于回答质量涨**, 如果判别器偏爱篇幅长、措辞像老师的回答, 学生就会靠堆字数拿高分. 判别器持续更新能缓解对旧规则的利用, 但业务上必须用独立正确率验收, 不能只看判别器分数.

**② [Rubric OPD](https://arxiv.org/abs/2605.07396) 把评分规则写成可读的文本.** 两个角色: Rubricator 对照同题的师生回答, 制定一套带权重的评分项(rubric); Verifier 按评分项逐项盲评(师生回答混排, 隐藏来源, 减少「这是老师写的所以给高分」的偏差). 两个角色都由教师模型担任, 参数不更新, 每批新回答重新生成 rubric. 第 $i$ 条学生回答的奖励是加权通过率:

$$
r_{i}=\frac{\sum_{k} w_{k} v_{i,k}}{\sum_{k} w_{k}}

$$

$v_{i,k}\in\{0,1\}$ 是第 $k$ 项是否通过, $w_{k}$ 是权重. 举个例子: 评分项可以是「最终结果正确(权重 4), 方法合法(3), 中间无算术错误(2), 解释成立(1)」, 它把「方法合理但算错」和「完整做对」分开给分, 这是 0/1 verifier 做不到的粒度. 一条关键纪律: **同一轮同一道题的所有回答共用一套 rubric**, 否则宽松标准下的高分和严格标准下的低分没法比, 组内优势就失去共同尺度. rubric 可读, 便于检查老师奖励的究竟是正确性还是某种表达形式; 但它同样能被钻空子, 「提到检查结果」奖励的可能是一句空话, 而 Verifier 的判断本身也会出错.

GAD 要训练和维护评分模型, ROPD 的开销在持续制定标准和逐项评分; 两者的教师参考回答都可以缓存, 但 ROPD 每批仍要调模型. 共同点是都不再需要教师 logits 和 tokenizer 对齐, 回答级奖励也不要求它等于白盒那套 reverse KL 的 sequence-level 目标, **学不学得好的判据, 从「分布匹配得多好」换成了「构造出的奖励能不能反映真正值得学的行为」**.

## 7. Reward 与 Teacher 怎么放进同一个框架

**① 同一个接口, 同一个损失.**

第 6 节结尾说过, PG-style OPD 最大的吸引力是和 RL 共用 Policy Gradient 接口. 到这一步, 一件漂亮的事情发生了: Teacher Advantage 和 RL Advantage 可以写进同一个损失. 普通 RL: $\mathcal L_{RL}=-\mathbb E[A_{t}^{R}\log\pi_{\theta}(a_{t}|s_{t})]$; PG-style OPD: $\mathcal L_{OPD}=-\mathbb E[A_{t}^{T}\log\pi_{\theta}(a_{t}|s_{t})]$. 简单相加, 在最简单的情形下:

$$
\mathcal L=-\mathbb E\left[(A_{t}^{R}+\lambda A_{t}^{T})\log \pi_{\theta}(a_{t}|s_{t})\right]

$$

于是可以定义 $A_{t}^{total}=A_{t}^{R}+\lambda A_{t}^{T}$: **Reward 给一个 Advantage, Teacher 再给一个 Advantage, 两种学习信号共同推动 Policy.** 但「Loss 相加」和「Reward 相加」不是一回事: 两项恰好都是 PG 形式时, 数学上可以整理成 $A^{R}+\lambda A^{T}$ 共同加权 $\log\pi$; 这并不意味着要把 Teacher Signal 塞进环境奖励($r_{t}'=r_{t}^{env}+\lambda r_{t}^{T}$)再重算 Return, GAE, 训 Critic, 那是另一个层次的问题. 至少要区分: **objective-level combination 与 environment reward shaping, 不是同一个概念.** 第 6 节里 MiMo 的加法和 RLSD 的乘法, 就是这个框架下两种不同的结合方式.

**② 为什么两个信号都需要.**

前面各节已经分别给过答案, 这里只收成两句.

- **Reward 侧**: 它直接对应任务目标, 保留超越教师的可能性, 只要出现 $R(\tau)>R(\tau_{T})$ 的轨迹, RL 就会奖励它; 而纯蒸馏的天花板就是 Teacher 本人($\pi_{\theta}\to q$, Teacher 做不到的学生也没动力做).
- **Teacher 侧**: 它大幅缩小搜索空间, 1000 条候选轨迹, Reward 只告诉你第 927 条是 1, Teacher 直接告诉你在 State 1 上 A 比 B 好.

换成 Bias-Variance 的语言: Teacher 信号稠密, 低方差, 探索成本低, 但可能有偏(Teacher 不一定最优); Reward 信号与任务目标对齐, 能超越教师, 但稀疏, 高方差, 信用分配困难. **现代后训练越来越像在解同一个问题: 用 Teacher 降低方差和探索成本, 用 Reward 防止 Teacher 把 Policy 锁死.**

**③ 怎么组合.**

所以「纯 RL vs 纯 Distillation」是个错误提法. 技术史上这类「二选一」反复出现过, 结局往往一样: **两种技术不冲突, 是互补**. Long Context 和 Memory, 最后是合用; Planning 和 Reactive Policy, 也是合用. RL 和 Distillation 同理. 该问的是 什么时候, 以什么比例、什么形式用.

### 7.1 学习什么时候应该相信 Teacher

「以什么比例」最朴素的回答是常数 $\lambda$, 但这明显不是终态. 训练早期 Student 很弱, Teacher $q$ 远强于 $\pi_{\theta}$, Teacher Signal 价值最大, $\lambda_{T}$ 应该大; 随着 Student 变强, $\pi_{\theta}\to q$, Teacher 能提供的新信息越来越少, 某些状态上学生甚至已经超过教师, 这时继续强迫 $\pi_{\theta}\to q$ 反而拖累学习. 一个自然的方向是把比例写成状态的函数:

$$
\lambda_{T}=f(\text{Student competence, Teacher confidence, task reward, state})

$$

**不是永远相信 Teacher, 而是学习什么时候应该相信 Teacher.** 也就是说, $\lambda_{T}$ 不该是手调的常数, 而是一个由状态决定的控制变量: Student 在每个 state 上需要判断,

- 它很确定而且比我强 → 多听;
- 它和 Reward 冲突 → 信 Reward;
- 它自己不确定 → 少蒸;
- 我已经更强 → 让它退休.

到这一步, 蒸馏不再是一个固定 Loss, 而是一种可选的控制信号. 第 6 节的 $\pi$-Distill 用 evidence masking 按证据裁剪蒸馏位置, RLSD 逐步减弱教师权重, 其实都是这个方向的早期形态, 只不过「相不相信」目前还是人手写的日程, 不是学出来的判断.

## 8. 这段历史真正的 Punchline

回看来时路: 最开始我们认为学习是复制专家的行为(BC); 后来我们认为学习应该不问专家, 自己根据结果探索(RL), 或者先问专家再探索; 再后来我们发现, 如果已经有人知道答案, 完全从零探索是巨大的浪费(把 Teacher 请回来).

每一代方法都是在上一代的前提崩塌之处长出来的, 而成熟的系统会 **Imitation for guidance, RL for autonomy.** 用一句更直观的话说: **Teacher 告诉你「别人会怎么做」, Reward 告诉你「这样做到底好不好」.**

这就是为什么有了 Reward 以后, 我们还是要把 Teacher 请回来.
