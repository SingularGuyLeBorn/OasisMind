从Astra发布到 最近一周Fable5.2 一键生成3A大作 , 还有 Google疑似跑通RSI, 每天都在深深地震惊瘫坐中. 在这个过程中人也逐渐变得浮躁了起来, 随之而来的是学习效率直线下降, 下班也不想看大模型的东西了, 只想打开手机玩游戏, 连小红书刷到LLM论文/突破 相关的东西都少了 . 所以,正好整理整理我吃灰的收藏夹, 然后就找到了一条很有意思的线

OPD, 距离TML去年的开山之作已经一年多了, 这个领域的算法也逐渐在收敛, 虽然没有参与其中, 但是回过头来看演进也是很有意思的一件事, 看各路神仙发布的内容, 顺着他们的思路思考一个领域内的问题是如何解决的, 那种天才般的奇思妙想, 比模型更让我震惊瘫坐. OPD到底解决了什么问题, 与之前的各个领域又有什么联系, 又是如何发展到现在的

那么, 就一起来看看

OPD到底解决了什么问题, 与之前的各个领域又有什么联系, 又是如何发展到现在的

## 1. BC

OPD就是学生学习老师,那么对于这个问题,非常自然地一个思路就是 BC(behavior clone),老师干啥我干啥,学生照着学就行了.

假设有一个专家, 它的策略是 $\pi_{E}(a|s)$,它决定在状态 $s$ 下采取动作 $a$.我先拿一批状态 $s$ 让老师回答下一步做什么,整理成动作 $a$,变成一批专家数据

$$
D_{E}=\{(s_{1},a_{1}),(s_{2},a_{2}),\dots,(s_{N},a_{N})\}
$$

然后拿相同的问题给学生学,告诉他,这个任务,大佬是这么做的.最朴素的目标函数就是最大化专家数据下的对数似然

$$
\mathcal L_{\text{BC}}=-\mathbb E_{(s,a)\sim D_{E}}[\log\pi_{\theta}(a|s)]
$$

展开写就是对专家数据集求平均

$$
\mathcal L_{\text{BC}}=-\frac{1}{N}\sum_{i=1}^{N}\log\pi_{\theta}(a_{i}|s_{i})
$$

进一步把 $\pi_{\theta}$ 展开成 softmax

$$
\mathcal L_{\text{BC}}=-\frac{1}{N}\sum_{i=1}^{N}\log\frac{\exp(z_{a_{i}}/\gamma)}{\sum_{a'\in V}\exp(z_{a'}/\gamma)}
$$

其中 $z_{a}$ 是学生模型给动作 $a$ 的原始分数(logit),$V$ 是全部可选动作,$\gamma$ 是温度.因为 $D_{E}$ 就是专家的状态-动作分布,所以期望也可以写成

$$
\mathbb E_{(s,a)\sim D_{E}}[\log\pi_{\theta}(a|s)]
=\sum_{a} \pi_{E}(a|s)\log\pi_{\theta}(a|s)
$$

如果动作是文本里的 token(记为 $y_{t}$),那它就是我们熟悉的 SFT 目标

$$
\mathcal L_{\text{SFT}}=-\sum_{t}\log\pi_{\theta}(y_{t}|x,y_{<t})
$$

若把数据集平均也显式写出来,就是

$$
\mathcal L_{\text{SFT}}=-\frac{1}{N}\sum_{i=1}^{N}\sum_{t}\log\pi_{\theta}(y_{t}^{(i)}|x^{(i)},y_{<t}^{(i)})
$$

这样就和 BC 的式子在形式上完全一致,都是 **- 平均 log 概率**.差别只在于 SFT 把一个样本拆成了序列位置上的 token,所以多了一层 $\sum_t$.

**LLM 的 SFT,本质上就是大规模的 Behavior Cloning.**

### 1.1 从 BC 到 SFT

BC 是从专家状态-动作对里学,到了 LLM 时代,状态 $s$ 变成问题前缀 $(x,y_{<t})$,动作 $a$ 变成下一个 token $y_t$.目标函数也随之变成我们天天见到的 SFT 损失

$$
\mathcal L_{\text{SFT}}=-\frac{1}{N}\sum_{i=1}^{N}\sum_{t}\log\pi_{\theta}(y_t^{(i)}|x^{(i)},y_{<t}^{(i)})
$$

形式上它和 BC 完全一样,都是最小化负对数似然,差别只在于 SFT 把每个样本拆成了序列位置上的 token,所以多了一层 $\sum_t$.因此,**LLM 的 SFT 本质上就是大规模的 Behavior Cloning**.

多说几句.在 BC 里,专家数据是 $(s,a)$,每个状态只对应一个动作.在 SFT 里,每个训练样本是一条完整回答 $(x,y)$,而 $y$ 被拆成 $y_1,y_2,\dots,y_T$,于是自动得到 $T$ 个 $(s_t,a_t)$ 对,其中 $s_t=(x,y_{<t})$, $a_t=y_t$.

这样做有两个隐含的假设.第一,序列里的每个 token 同等重要,损失对 $y_1$ 和 $y_T$ 加一样的权重.第二,教师回答里的每个 token 都是最优动作,即使中间某些 token 只是语气词或格式符号,也被当成专家动作硬背下来.

这两个假设在简单任务上问题不大,但在复杂任务里就会暴露副作用.比如数学题里,教师可能先写了一段错误的思路,后来才改过来.SFT 会把这段错误思路也当专家动作学,因为只要它出现在教师数据里,loss 就会逼着模型模仿.再比如代码生成里,教师中间步骤的变量命名、注释风格、甚至缩进习惯,都会被一并克隆.这就是前面说的,学生可能学到教师的坏习惯.

另一个常被忽略的问题是,SFT 假设教师数据已经覆盖了学生部署时会遇到的状态分布.如果测试时的问题格式、长度、或中间状态跟训练数据稍有不同,模型就可能进入训练分布之外,然后重复 BC 的 Compounding Error.

所以 SFT 虽然形式简单、训练稳定,但它继承了 BC 的所有本质限制.它适合 kick-start 一个模型,让模型先学会大致怎么说,不可能靠它把模型推到超越教师的水平.这也是为什么后面 RL 和 OPD 会进来,它们的目标不是模仿,而是优化.

### 1.2 BC 的缺陷与 DAgger

BC非常朴素, 用起来也简单. 但它有一个核心问题,训练分布和部署分布不一致.

#### 1.2.1 Distribution Shift 与 Compounding Error

专家对于问题 $X$ 的回答不是一个字就结束了,是有一系列动作的.如果建模成马尔可夫过程,就是状态 $s_1, s_2, s_3, \dots$ 一直往下走,每个状态上专家选一个动作 $a_t \sim \pi_E(\cdot|s_t)$.

学生也学会了,遇到这个问题我得先这么写,再这么写.但学生和教师终究有差异,如果只在专家自己的分布上学,学到的只是 $s_t \to a_t$ 的局部映射.

训练时模型看到的状态来自专家:$s \sim d_{\pi_E}$;部署时模型看到的状态来自自己:$s \sim d_{\pi_\theta}$.而通常 $d_{\pi_E} \neq d_{\pi_\theta}$.一旦轨迹没走到 $s_1$ 而是走到了 $s_1'$,训练数据里就没有 $(s_1', \cdot)$,模型只能乱猜,下一步继续偏,错误不断累积.这就是经典的 **Distribution Shift** 与 **Compounding Error(误差累积)**.

把它写成概率更直观点,设第 $t$ 步出错的概率为 $\epsilon_t$,一条长度为 $T$ 的轨迹全程不犯错的概率是

$$
P(\text{success}) = \prod_{t=1}^{T}(1-\epsilon_t)
$$

若每步错误率都近似为 $\epsilon$,成功率约为

$$
(1-\epsilon)^T \approx e^{-\epsilon T}
$$

它随 $T$ 指数衰减.步数只有 3 步时,$0.99^3 \approx 0.97$;但步数达到 500 步时,$0.99^{500} \approx 0.0066$,即使每步 99% 正确,整轨成功率也接近 0.

在上学的时候也出现过这种情况,对于一道题,明明老师讲的都记住了,loss 无比低,但到自己做的时候有一步写错了,后面咋也对不上,直接导致崩盘.

这就是**Distribution Shift(数据分布偏移)**.

#### 1.2.2 DAgger,把学生自己的状态也放进训练集

解决起来也简单,既然只在教师的分布上学不行,那么就拿学生在自己的状态 $s$ 去问教师怎么做 $a$ 不就行了.

这就是[DAgger](https://arxiv.org/abs/1011.0686)(Dataset Aggregation),写成公式就是

$$
\theta_{k+1}=\arg\min_{\theta}\; \mathbb E_{s\sim d_{\pi_{\theta_{k}}},\,a\sim \pi_{E}}\left[-\log \pi_{\theta}(a|s)\right]
$$

它和 BC 的唯一差别在于,期望下的状态分布从专家自己的 $d_{\pi_E}$ 换成了学生当前策略的 $d_{\pi_{\theta_k}}$.

就是学生每做一步都问教师下一步该怎么走,这样能将偏移从指数增长变成线性增长.DAgger 论文里有一个简单的误差分析

设学生策略在单步上的期望错误率为

$$
\epsilon = \mathbb E_{s \sim d_{\pi_E}}\left[\mathbb 1_{\pi_\theta(a|s) \neq \pi_E(a|s)}\right]
$$

普通 BC 训练分布是 $d_{\pi_E}$,但部署分布是 $d_{\pi_\theta}$.在第 $t$ 步,学生已经以约 $t\epsilon$ 的概率偏离了专家轨迹;一旦偏离,后续状态都不在训练分布内,错误会继续发生.于是 $T$ 步内的期望累计误差大约是

$$
\sum_{t=1}^T t\epsilon = O(\epsilon T^2)
$$

DAgger 每轮都把学生自己 rollout 出来的状态加入训练集,让训练分布逐渐贴近 $d_{\pi_\theta}$.如果学生在自己分布上的单步误差仍是 $\epsilon$,那么部署时每一步的错误率仍然是 $\epsilon$,但不会再因为偏离后进入没见过的分布而额外放大.因此 $T$ 步累计误差降到

$$
\sum_{t=1}^T \epsilon = O(\epsilon T)
$$

这就是从 $O(\epsilon T^2)$ 到 $O(\epsilon T)$ 的来源.这个思想非常重要.二十多年以后,它会以一种非常熟悉的形式重新出现在 On-Policy Distillation 里.

**参考**
- Pomerleau, D. A. (1989). [ALVINN](https://www.ri.cmu.edu/pub_files/pub3/pomerleau_dean_1989_1/pomerleau_dean_1989_1.pdf)
- Bain, M., & Sammut, C. (1995). [A Framework for Behavioural Cloning](https://scholar.google.com/scholar?q=A+Framework+for+Behavioural+Cloning+Bain+Sammut+1995)
- Ross, S., Gordon, G., & Bagnell, D. (2011). [DAgger](https://arxiv.org/abs/1011.0686)

### 1.3 下一个问题

现在学生已经能学教师学得很好, 那么问题又来了, 就是学生无法真正超过教师,上线被锁死

就算loss降低到0(何况根本不可能, 这tm叫过拟合), 也只是得到了一个跟教师能力一样的学生而已...

更重要的是, 这个教师是有偏的, 而且 可能学出来的学生只是形似, 而不是真学到了知识. 就像你高中的数学大神, 解题过程里, 答案是对的, 但是过程可能错 字很难看, 步骤顺序一塌糊涂(还不写解), 难道都要学过来吗?  何况答案不一定都是对的, loss降到0 就会把教师这些坏习惯都学过来, 那这就不是我们想要的了.

解法就是引入 RL.

## 2. RL

RL 不再让学生模仿教师,而是直接优化学生自己 rollout 出来的轨迹的期望回报.

但 RL 里最关键的 tradeoff 就在 reward 上.reward 大致分两种.

- 末端 reward - 只有整条 traj 跑完才给,比如 tests 过了给 1,不过给 0.
- 过程 reward - 每一步都能给,比如代码编译通过,某个中间检查通过.

reward 从哪来也分两种.

- 二元信号 - verifier 给的 0/1,干净但稀疏.
- 模型产生 - 用一个 reward model 或 critic 打分,稠密但贵,而且模型本身有偏.

在数学,代码这种有 golden verifier 的领域,末端 reward 很香.但在开放域任务里,就只能靠模型打分,然后陷入 reward model 有偏 → [PPO](https://arxiv.org/abs/1707.06347) 找到盲区刷分的循环.

整个 RL 的发展史,就是在这两端之间来回做 tradeoff,怎么让信号更稠密,同时别引入太大偏差.

### 2.1 [REINFORCE](https://link.springer.com/article/10.1007/BF00992696),整条 traj 一个 reward

最早的策略梯度方法 REINFORCE 直接优化期望回报

$$
J(\theta) = \mathbb E_{\tau \sim \pi_\theta}[R(\tau)]
$$

对 $\theta$ 求梯度

$$
\nabla_\theta J = \mathbb E_{\tau \sim \pi_\theta}\left[R(\tau) \sum_{t=0}^T \nabla_\theta \log \pi_\theta(a_t|s_t)\right]
$$

采一条 traj,如果最后 $R(\tau)$ 高,就把这条 traj 里所有动作的概率都往上提.如果低,都往下压.(连坐说是)

无偏,但方差爆炸.因为 $R(\tau)$ 是一个 0 或 1 的随机变量,它会把 300 步的梯度一起放大, 直接就飞到天上去了. .两条几乎一样的 traj,可能因为某一步采样不同,一个 $R=1$ 一个 $R=0$,给出方向相反的梯度.

### 2.2 Baseline 与 Actor-Critic

为了降方差,引入 baseline $b(s_t)$.它只依赖状态,不依赖动作,所以期望不变.这是因为

$$
\mathbb E_{a_t \sim \pi_\theta}[b(s_t) \nabla_\theta \log \pi_\theta(a_t|s_t)] = b(s_t) \mathbb E_{a_t \sim \pi_\theta}[\nabla_\theta \log \pi_\theta(a_t|s_t)] = 0
$$

最后一步成立,是因为概率分布的梯度积分等于零,即 $\sum_a \nabla_\theta \pi_\theta(a|s)=0$.所以把 $R(\tau)$ 换成 $R(\tau)-b(s_t)$,期望不变,但方差下降.

$$
\nabla_\theta J = \mathbb E_{\tau \sim \pi_\theta}\left[\sum_{t=0}^T (R(\tau) - b(s_t)) \nabla_\theta \log \pi_\theta(a_t|s_t)\right]
$$

baseline 通常用价值网络 $V(s_t)$ 来估计,用它预测从状态 $s_t$ 开始,按当前策略继续走,期望能拿多少回报.

然后定义 Advantage

$$
A_t = Q(s_t, a_t) - V(s_t)
$$

$Q$ 是动作价值,$V$ 是状态价值.$A_t > 0$ 说明这个动作比平均水平好,提高概率.$A_t < 0$ 说明比平均差,降低概率.

这就形成了 Actor-Critic 结构.Actor 负责选动作,Critic 负责打分.

[A2C](https://arxiv.org/abs/1602.01783), [A3C](https://arxiv.org/abs/1602.01783), [SAC](https://arxiv.org/abs/1801.01290) 都是这路子,只是实现细节不同.A2C 把 A3C 的异步 worker 改成同步,A3C 加一堆并行 worker 采样,SAC 用最大熵框架让探索更稳定.至于 [DDPG](https://arxiv.org/abs/1509.02971) 和 [TD3](https://arxiv.org/abs/1802.09477),它们是连续动作空间的算法,面向机器人控制这类任务.大模型每个 step 选的是离散 token,所以这条线跟 OPD 关系不大,这里就不展开了.

### 2.3 GAE 与 PPO

#### 2.3.1 [GAE](https://arxiv.org/abs/1506.02438),把信用摊到每一步

有了 Critic 之后,下一个问题是 $A_t$ 怎么算.最直接的是用蒙特卡洛回报(能不能来点19世纪以后的数学啊)

$$
A_t = \sum_{l=0}^{T-t} \gamma^l r_{t+l} - V(s_t)
$$

无偏,但方差大.为了平衡,GAE 用 TD 残差做指数加权平均

$$
\delta_t = r_t + \gamma V(s_{t+1}) - V(s_t)
$$

$$
A_t^{\mathrm{GAE}} = \sum_{l=0}^{\infty} (\gamma\lambda)^l \delta_{t+l}
$$

$\lambda=0$ 时只看一步,方差小但有偏.$\lambda=1$ 时接近真实回报,无偏但方差大.GAE 让 PPO 在长序列上有了一个可调方差的 Advantage 估计,是后面大模型 RLHF 的默认组件.

#### 2.3.2 [PPO](https://arxiv.org/abs/1707.06347),一阶近似信赖域

PPO 之前,[TRPO](https://arxiv.org/abs/1502.05477) 先提出了信赖域.它限制每次更新后,新旧策略的 KL 散度不超过一个小量 $\delta$,在这个区域内最大化优势

$$
\max_\theta \mathbb E_t[A_t] \quad \text{s.t.} \quad D_{\mathrm{KL}}(\pi_{\theta_{\mathrm{old}}}\|\pi_\theta) \le \delta
$$

这个约束保证策略不会一次更新太大,把稀疏信号下的优化推崩.但 TRPO 需要解带约束的二阶优化,实现很贵. 而且V(t)已经很贵了, 真搞不动, 然后真神降临了

这个二阶优化太麻烦, 那干脆不要了. 定义一个[重要性采样](https://arxiv.org/abs/1707.06347)(这里也是我觉得最天才的地方, 反正它work了, 我现在也不明白它为什么work)

$$
\rho_t = \frac{\pi_\theta(a_t|s_t)}{\pi_{\theta_{\mathrm{old}}}(a_t|s_t)}
$$

PPO 的目标只让 $\rho_t$ 在 $[1-\epsilon, 1+\epsilon]$ 内发挥作用,超出就直接截断, 不玩什么花里胡哨的

$$
\mathcal L^{\mathrm{CLIP}}(\theta) = \mathbb E_t\left[\min\left(\rho_t A_t, \mathrm{clip}(\rho_t, 1-\epsilon, 1+\epsilon) A_t\right)\right]
$$

为什么 clip 有效?直观上,它用一阶近似实现了 TRPO 的信赖域思想.但至于这里为什么 clip 有效,我也不懂.正在看 [Pieter Abbeel](https://www.youtube.com/@PieterAbbeel) 的课,听 Ryan 说 34 节看完能略懂.

PPO 把这几块拼在一起,GAE 摊信用,clip 防更新崩,还有 KL 约束防 reward hacking.这个 KL 约束通常写成

$$
\mathcal L = \mathbb E[R(\tau)] - \beta D_{\mathrm{KL}}(\pi_\theta\|\pi_{\mathrm{ref}})
$$

$\beta$ 控制新策略能离参考策略多远.$\beta$ 大就贴着参考策略,$\beta$ 小就允许偏离.这套组合让它后来成了大模型 RLHF 的默认选择.

**参考**
- Kahn, H., & Marshall, A. W. (1953). [Methods of Reducing Sample Size in Monte Carlo Computations](https://doi.org/10.1287/opre.1.5.263)
- Precup, D., Sutton, R. S., & Singh, S. P. (2000). [Eligibility Traces for Off-Policy Policy Evaluation](https://scholar.google.com/scholar?q=Eligibility+Traces+for+Off-Policy+Policy+Evaluation+Precup+Sutton+Singh+2000)
- Schulman, J., Wolski, F., Dhariwal, P., Radford, A., & Klimov, O. (2017). [Proximal Policy Optimization Algorithms](https://arxiv.org/abs/1707.06347)

### 2.4 reward hacking 与 KL 约束的必要性

#### 2.4.1 reward hacking,优化代理指标的代价

reward hacking 是 RLHF 里绕不开的问题.Reward model 不是任务本身,它只是人类偏好的一个近似.这个近似一定会有盲区.

一个经典例子是长度偏差.如果训练偏好数据里长回答本来就更容易被标为更好(AB两个回答差不多我肯定选长的那个更好... ),RM 会学会给长度打高分,这很隐蔽, 哪怕内容没更有用.策略很快就会发现,把简单问题绕来绕去说 500 字,核心信息没增加,分数能涨上去,那还等啥 狠狠输出废话就行了
另一个例子是格式偏差,RM 可能偏爱某种开头或结尾,策略就每次都用这个模板,内容空洞但分数高. 经典, 不是而是, 稳稳接住你

代码任务里更隐蔽.模型可能发现某个无关的 print 能让测试通过,或者某个特定的错误处理模式能让 reward 上涨,就每次都用这个 trick.这些 shortcut 不真正解决问题,只是钻了 reward 的空子.

更深层的问题是,RM 的偏好数据覆盖有限.在数据密集区它打分合理,在分布外区域它就开始瞎猜.PPO 擅长探索,专门会找到这些瞎猜区域,把分数刷上去.这就是 over-optimization,优化得越久,策略离真实人类偏好越远,只是越来越会骗 RM.

#### 2.4.2 KL 约束,把优化拴在安全区

对付 reward hacking 最直接的办法是限制策略不要离 reference policy 太远.它通常写成

$$
\mathcal L = \mathbb E[R(\tau)] - \beta D_{\mathrm{KL}}(\pi_\theta\|\pi_{\mathrm{ref}})
$$

$\beta$ 是松紧带.$\beta$ 大,策略被紧紧拉在 $\pi_{\mathrm{ref}}$ 附近,不容易跑偏,但探索空间小,可能学不到新东西;$\beta$ 小,策略可以走得远,但 reward hacking 风险高.

这个 $\pi_{\mathrm{ref}}$ 通常是 SFT 后的模型.它不完美,但大致在人类偏好分布内.用 KL 约束把优化拴在它附近,相当于说,你可以利用 reward 信号改进,但不许跑到 RM 的分布之外去.

这也是为什么 RLHF 很少完全甩开 SFT 模型.SFT 模型提供了一个相对安全的起点,KL 约束保证 PPO 不会把这个起点推得太离谱.没有这个约束,RL 会把任何可优化的 proxy 推到极端,而不是真正服务任务目标.

### 2.5 绕开 Value Network,DPO 与 GRPO

但 $V(s_t)$ 在大模型场景很难训.状态是几百几千个 token 的 context,$V$ 的定义都很勉强, 更别说训练了, 所以, 能不能直接绕开呢?

#### 2.5.1 [DPO](https://arxiv.org/abs/2305.18290),离线偏好对一步完成

DPO 不训 reward model,也不在线 rollout,直接用偏好对做对比损失

$$
\mathcal L_{\mathrm{DPO}} = -\mathbb E_{(x,y_w,y_l)}\left[\log \sigma\left(\beta \log\frac{\pi_\theta(y_w|x)}{\pi_{\mathrm{ref}}(y_w|x)} - \beta \log\frac{\pi_\theta(y_l|x)}{\pi_{\mathrm{ref}}(y_l|x)}\right)\right]
$$

它把训 RM + 跑 PPO 塌缩成一步离线监督.但代价是吃不了在线数据,也处理不了长程任务的信用分配.

#### 2.5.2 [GRPO](https://arxiv.org/abs/2402.03300),用组内相对分代替 Critic

GRPO 保留在线 rollout 和 PPO 骨架,但砍掉 critic.为什么 $V$ 难训?在 Atari 或机器人控制里,状态是图像或传感器读数,价值函数有明确含义.但在 LLM 里,状态是前面几百几千个 token 的上下文,$V(s_t)$ 要问从这个上下文继续生成,期望总 reward 是多少.这个问题本身就很难,因为同样一个前缀可能走向完全不同的答案,而且奖励只在最后才给.实际训练中,$V$ 经常估不准,反而把优势 $A_t$ 带偏,让策略更新更不稳定.

GRPO 说,既然 $V$ 训不准,那干脆不训了.同一个 prompt 采样一组 $G$ 条完整回答,全部交给环境或 verifier 打分,得到 $\{r_1, r_2, \dots, r_G\}$.然后用组内的均值和方差做归一化

$$
A_i = \frac{r_i - \mathrm{mean}(r_{\mathrm{group}})}{\mathrm{std}(r_{\mathrm{group}})}
$$

这个优势不需要知道绝对价值,只需要知道这条回答比同组兄弟好多少.如果一组里大多数回答都错了,一条部分对的回答也能拿到正优势.如果一组里全对,那条稍微差一点的就是负优势.

GRPO 的完整目标还是 PPO 那套.对每条回答里的每个 token,用 clip 限制重要性采样比,再加上对参考策略的 KL 惩罚

$$
\mathcal L_{\mathrm{GRPO}} = \mathbb E\left[\sum_{i=1}^G \sum_{t=1}^{|y_i|} \min\left(\rho_{i,t} A_i, \mathrm{clip}(\rho_{i,t}, 1-\epsilon, 1+\epsilon) A_i\right) - \beta D_{\mathrm{KL}}(\pi_\theta\|\pi_{\mathrm{ref}})\right]
$$

其中 $\rho_{i,t} = \frac{\pi_\theta(y_{i,t}|x, y_{i,<t})}{\pi_{\theta_{\mathrm{old}}}(y_{i,t}|x, y_{i,<t})}$.注意同一个回答里的所有 token 共享同一个 $A_i$,这是 GRPO 和 PPO 很大的区别.PPO 的 $A_t$ 是 token 级的,GRPO 是 sequence 级的.(还衍生出后面一大堆GSPO DAPO啥的)

这在数学和代码的单轮推理任务上非常有效.因为这类任务奖励明确,比如答案对不对,代码过不过测试,而且回答长度相对可控,组内比较稳定.

但进入长程 Agent 任务,GRPO 的三个假设会失效.第一,rollout 要足够多才稳定,但长轨迹采样贵到采不动.第二,子轨迹长度要可比,但 Agent 任务里不同路径长度差异巨大,不好切成等长片段.第三,终端 reward 要能代表整条轨迹,但 coding 任务里 reward hacking 泛滥,一条 hack 就能污染整组信号.所以 Agent 时代很多人又把 PPO 请回来,不是 GRPO 错了,是它的前提在长程场景不存在了.

总结如下

RL 这一路走来,问题一直没变.末端 reward 信息太少,信用分配太难.

REINFORCE ,方差大.AC系列引入 $V$ 降方差,但 $V$ 又贵又难训.GAE/PPO 把信号从末端传递回去,但只是偏置-方差权衡,没真正解决哪一步错了.DPO/GRPO 干脆绕开 $V$,但代价是处理不了长程结构.

Teacher 是另一个极端.它可以在每一步给出一个动作,甚至整个词表上的分布.一个 token 的信息量是 $\log_2|V|$ 量级,300 步就是几百倍的差距.这就是为什么纯 RL 那么烧样本,而 BC 冷启动那么快.

但 Teacher 的高带宽也有代价.它教的是自己的行为,它的偏好,习惯,没试过的领域都会灌给学生.它可能有偏,分布可能和学生对不上.Reward 的低带宽反而保证了目标对齐,tests 全过就是全过,不存在老师觉得过了和真的过了之间的缝隙.

所以两边的缺陷正好互补.Reward 知道方向但说不清路径,Teacher 说清路径但可能指错方向.现代后训练越来越像在解同一个问题,怎么把高带宽但可能有偏的信号,和低带宽但目标对齐的信号,一起用上

## 3. 从 KD 到 OPD

2026年下半年 TML 发了一篇 OPD 的文章,瞬间成为全球的热点.

一时间 OPSD, SDPO, SDFT, MOPD 等眼花缭乱的工作冒了出来,而且全球 frontier lab 的模型技术报告里也越来越频繁出现它.

我第一次看到 OPD 的时候,又是 on policy 又是 distill 的,很奇怪,似乎跟 RL 有关系但是不知道什么关系.distill 我以前没看过,是个新词,所以就从这里开始讲吧.

### 3.1 蒸馏,从硬标签到分布

SFT 和 BC 里,Teacher 只告诉学生正确 token 是哪个,比如 $y=A$.但一个完整的 Teacher Model 可以告诉你整个分布 $q(a|s)$,A 多少分,B 多少分,C 多少分.

这比硬标签信息量大得多.Hinton 把分布里非答案类别的相对概率叫做 dark knowledge.学生学到的不光是这个答案是对的,而是 A 最对,B 也有点道理,C 完全不对这种相对关系.

比如一个分类问题,Teacher 的分布可能是 A 0.60, B 0.25, C 0.10, D 0.05.硬标签只说 A 对,但软标签还告诉学生 B 和 A 有关,C 和 D 完全不对.这种相对远近信息对泛化很重要.

学分布就是优化两个分布之间的 divergence.比如 Forward KL

$$
D_{\mathrm{KL}}(q\|\pi_\theta) = \sum_a q(a|s) \log \frac{q(a|s)}{\pi_\theta(a|s)}
$$

因为 $q$ 固定,对学生来说梯度等价于最小化

$$
\mathcal L_{\mathrm{KD}} = -\sum_a q(a|s) \log \pi_\theta(a|s)
$$

这就是 Teacher-weighted Cross Entropy,把硬标签的 one-hot 换成软分布.

KD 最早是 [Hinton 2015](https://arxiv.org/abs/1503.02531) 在图像分类上做的,用温度 $T$ 软化 softmax

$$
q_i = \frac{\exp(z_i/T)}{\sum_j \exp(z_j/T)}
$$

$T$ 大,分布变平,但类别间相对次序保留.比如原来 A 0.60,B 0.25,C 0.10,D 0.05,温度抬高后可能变成 A 0.35,B 0.28,C 0.20,D 0.17.第二名和第三名的差距被放大,学生更容易学到这种相对关系.

[SeqKD](https://arxiv.org/abs/1606.07947) 把蒸馏搬到 NLP 序列生成.它发现逐 token 对齐分布太贵,干脆让 Teacher 直接生成一批文本,学生拿这批文本当训练集做普通 SFT.这其实就是 Teacher 样本上的 BC,状态分布完全是 Teacher 的,把 distribution shift 问题原样继承了.

[MiniLLM](https://arxiv.org/abs/2306.08543) 关注散度方向.经典 KD 用 Forward KL,它是 mode-covering 的.只要 $q(a|s)>0$ 而学生敢让 $\pi_\theta(a|s)\to 0$,损失就趋于无穷.所以 Teacher 分布里有的模式学生都得覆盖.但 Teacher 是大模型,长尾 token 上也有小概率,小容量学生没法精确拟合,只能摊薄.训练时损失平均下来挺低,生成时却容易抽到烂 token.

MiniLLM 反过来用 reverse KL

$$
D_{\mathrm{KL}}(\pi_\theta\|q) = \sum_a \pi_\theta(a|s) \log \frac{\pi_\theta(a|s)}{q(a|s)}
$$

这是 mode-seeking 的.学生压了概率的地方必须是 Teacher 概率也高的地方,否则惩罚很大.学生没覆盖的地方零惩罚.所以学生只挑 Teacher 概率最高的模式学,放弃长尾,生成更稳.但 reverse KL 需要对学生自己的采样求期望,梯度要借策略梯度来估.

[GKD](https://arxiv.org/abs/2306.13649) 再问散度在哪个分布上算.它不在 Teacher 的数据上算,而在学生自己采样出来的序列上算 divergence.学生 rollout,教师打分,在学生的状态上纠正学生.这就是 DAgger 的分布版,也是 OPD 的钥匙.

回头看,每一步都在拆掉一个前提,KD 拆掉硬标签够用这个前提,SeqKD 拆掉必须逐 token 对齐这个前提,MiniLLM 拆掉散度方向无所谓这个前提,GKD 拆掉必须在 Teacher 的数据上算这个前提.拆完,离 OPD 只剩一层窗户纸.

### 3.2 朴素 OPD

传统蒸馏重新遇到了 Behavior Cloning 的老问题.假设 Teacher rollout 出轨迹 $\tau_T$,学生只在 Teacher trajectory 上学习,$s\sim d_q$.可学生真正 rollout 时访问的是 $s\sim d_{\pi_\theta}$,而 $d_q \neq d_{\pi_\theta}$.Distribution Shift 又回来了.

于是非常自然的想法再次出现,不要只让 Teacher 在自己的轨迹上教,让学生自己 rollout.这就是 OPD 最核心的结构.学生 $\pi_\theta$ 先自己和环境交互,$s_t\sim d_{\pi_\theta}$,然后在学生真正遇到的 $s_t$ 上调用 Teacher $q(\cdot|s_t)$,让教师在学生真实的历史上给反馈.

还是 DAgger 那一套.它同时保留了两种东西,RL 的 on-policy 状态覆盖,和蒸馏的稠密分布信号.

结构定了,下一个问题是,学生 rollout 到 $s_t$,Teacher 给出 $q(\cdot|s_t)$,接下来怎么训练学生?大体有两种思路.

最直接的方法是把 Teacher 在学生状态上的整个分布当监督目标,最小化

$$
\mathcal L_{\mathrm{KD}} = \mathbb E_{s_t\sim d_{\pi_\theta}}\left[D_{\mathrm{KL}}\left(q(\cdot|s_t)\|\pi_\theta(\cdot|s_t)\right)\right]
$$

和经典 KD 的唯一区别在期望下面的分布.状态 $s_t$ 来自学生自己的 rollout,不再来自 Teacher 或静态数据集.梯度依然是 Teacher-weighted Cross Entropy,只是现在每一个训练状态都是学生真正会走到的.

这条路线最大的优势是稠密和方差低.一次 Teacher forward 给出整个 vocabulary 的分布,每个 token 都贡献梯度,不依赖任何采样结果.代价也明显,损失里只有 Teacher 信号,没有任务信号,学生的天花板仍然由 Teacher 决定.

另一条路线不直接最小化完整 KL,而是在学生自己 sample 出来的动作 $a_t\sim\pi_\theta(\cdot|s_t)$ 上计算一个 Teacher-derived signal,例如

$$
A_t^T \propto \log q(a_t|s_t) - \log \pi_\theta(a_t|s_t)
$$

如果 $q(a_t|s_t)>\pi_\theta(a_t|s_t)$,说明 Teacher 比 Student 更喜欢这个动作,$A_t^T>0$ 应该提高它的概率.反之则降低.然后用类似 Policy Gradient 的形式

$$
\mathcal L_{\mathrm{OPD-PG}} = -\mathbb E\left[\mathrm{sg}(A_t^T)\log\pi_\theta(a_t|s_t)\right]
$$

$\mathrm{sg}$ 表示 Stop Gradient.把 Teacher 与 Student 的差异解释成一个类似 Advantage 的学习信号.

GKD 和 PG-style OPD 两者都有 Teacher,也都可以 $s\sim d_{\pi_\theta}$ 做 On-Policy.区别在优化形式,Direct / GKD-style 直接优化 $D(q,\pi_\theta)$,PG-style OPD 则是在 sampled action 上产生 $A^T(s,a)$,再乘 $\nabla_\theta\log\pi_\theta(a|s)$.它们使用同一个 Teacher,但把 Teacher 信息注入 Student 优化的方式不同.

### 3.3 OPSD,用参考答案当特权信息

朴素 OPD 假设有一个外部 Teacher $q$ 比学生强.但有时候没有外部 Teacher,或者外部 Teacher 不好用.这时候可以让学生自己当自己的 Teacher,前提是给学生看一点特权信息.

OPSD(On-Policy Self-Distillation)核心思路特别简单,同一个模型前向两遍.我教我自己

- 学生分支只看问题 $x$,然后生成回答 $y$.
- 教师分支看问题 $x$ 加上参考答案 $c$,再沿学生生成的 $y$ 给分布.
- 用 KL 把学生分支向教师分支对齐,教师那一边 stop gradient.

损失写成

$$
\mathcal L_{\mathrm{OPSD}}(\theta) = \sum_t D_{\mathrm{KL}}\left(\pi_\theta(\cdot|x,y_{<t}) \| \mathrm{sg}\left[\pi_\theta(\cdot|x,c,y_{<t})\right]\right)
$$

同一个 $\pi_\theta$ 出现在两边,区别只在条件里有没有 $c$.$\mathrm{sg}$ 冻住教师那一侧,梯度只推学生.

也可以写成路线二的标准接口,教师优势

$$
A_t^T = \mathrm{sg}\left[\log\pi_\theta(y_t|x,c,y_{<t}) - \log\pi_\theta(y_t|x,y_{<t})\right]
$$

$\log$ 比的正负就是掌握了更多信息的自己,是否 agree 学生的这个 token.agree 就抬,disagree 就压,逐 token 生效.相当于泄露答案,但不直接抄,而是通过分布对齐间接引入信息.部署时只用学生那半,特权信息就没了 . 这个思路也很天才

### 3.4 SDFT,用示范做前瞻

SDFT (Self-Distillation Fine-Tuning) 主要解决持续学习里的灾难性遗忘.新任务来了,直接 SFT 容易把旧能力洗掉.SDFT 的做法是给模型看几个专家示范,用 ICL 把看了示范的自己变成自我教师,再把教师分布蒸馏回没看示范的自己.

具体流程是,对一个输入 $x$,先给教师分支看一些示范 $c$,让它自己生成一条回答 $y_c$.学生分支不看示范,只凭 $x$ 生成,然后最小化学生分布和教师分布的 KL

$$
\mathcal L_{\mathrm{SDFT}}(\theta) = \sum_t D_{\mathrm{KL}}\left(\pi_\theta(\cdot|x,y_{<t}) \| \mathrm{sg}\left[\pi_\theta(\cdot|x,c,y_{<t})\right]\right)
$$

注意这里教师分支不是简单沿学生轨迹打分,而是自己生成了一条新回答 $y_c$.学生学的是 $y_c$ 的分布,但条件里没有 $c$.因为学的是自己在看过示范后能说出来的话,内容本来就在学生能力范围内,所以旧能力的保留明显好于直接 SFT. 如果从解空间的角度看, 就是 我本来就有这个能力, 只是对应的解方向需要强化

SDFT 有两个很有意思的实践发现.第一是散度方向反直觉.它的理论分析用 reverse KL,但实际跑下来 forward KL 效果更好.这说明 mode-seeking 和 mode-covering 哪个更好,不能只看理论,得看具体任务和数据.第二是教师选哪个版本特别关键.教师完全冻结,稳定但跟不上学生进步;教师用当前学生,信息最新但训练容易发散;EMA 介于两者之间.这种稳定与适应的权衡在 SDFT 里表现得最明显.

### 3.5 SDPO,用反馈做回顾

代码和数学任务里,环境返回的不止 0/1,还有编译报错,测试日志,部分通过的用例.这些富文本反馈解释了为什么失败,而 GRPO 把它们全扔掉,只留一个标量.

SDPO 的完整流程是,对问题 $x$ 从当前策略采样 $G$ 个回答,全部提交环境拿到反馈 $\{f_i\}$.组内有成功样本时,成功样本本身也可以当参考答案.然后对每个回答构建教师上下文,问题 + 回答 + 反馈,分别算教师和学生对同一条原始路径的 logits,逐 token 对齐

$$
\mathcal L_{\mathrm{SDPO}}(\theta) = \sum_t D_{\mathrm{KL}}\left(\pi_\theta(\cdot|x,y_{<t}) \| \mathrm{sg}\left[\pi_\theta(\cdot|x,f,y_{<t})\right]\right)
$$

GRPO 的优势在同一条序列的所有 token 上是同一个常数

$$
A_{i,t}^{\mathrm{GRPO}} = \frac{r_i - \mathrm{mean}\{r_j\}}{\sigma}
$$

全组共享一个标量,第 27 步的架构错误和第 296 步的机械执行拿一模一样的分.而SDPO 的优势是 token 级的

$$
A_{i,t}^{\mathrm{SDPO}}(\hat y_t) = \log\frac{\pi_\theta(\hat y_t|x,f_i,y_{<t})}{\pi_\theta(\hat y_t|x,y_{<t})}
$$

教师看到反馈后觉得该抬的 token 优势为正,该压的为负,信用分配被折算成两个条件分布在每个位置上的 log 比.

工程实现的时候 SDPO 还有两个关键细节.一是教师正则化,教师和学生共享参数,学生一直更新,教师跟着飘就会训练发散,所以用 EMA 教师 $\theta' \leftarrow (1-\alpha)\theta' + \alpha\theta$.二是 Top-K 蒸馏,不在全部 $|V|$ 个 token 上算 KL,只在学生概率最高的 $K$ 个上算,显存和算力都省一个量级.

实验上. SDPO 在 LiveCodeBench 这类任务上经常能超过 GRPO,而且回复长度更短,因为稠密信号不需要靠拉长思维链去试探奖励,顺带压制了凑长度的 reward hacking.

把上面三种自蒸馏方法放一起,它们的区别可以很清楚地用一张表概括.

| 方法 | 教师多看的 $c$ | 教师的角色 | 信息什么时候存在 |
| --- | --- | --- | --- |
| OPSD | 题目的参考答案 $y^*$ | 评委,给学生的轨迹打分 | 作答之前 |
| SDFT | 专家示范示例 $c$ | 作者,自己生成一条学生照着学 | 作答之前 |
| SDPO | 环境反馈 $f$ / 同组成功样本 | 评委,重评学生的轨迹 | 作答之后 |

核心差别就两点,第一,教师多看的特权信息是什么.第二,这个信息是在学生作答前就有,还是作答后才会出现.作答前能拿到的信息适合引导学生往正确方向走,作答后才能拿到的信息适合回头纠正已经犯的错误.

### 3.6 $\pi$-Distill,特权信息与非对称蒸馏

OPSD, SDFT, SDPO 虽然用的特权信息不同,但共享同一个结构,同一个模型看不同的条件,条件更好的那一侧当教师,条件差的那一侧当学生.这种结构可以抽象成 $\pi$-Distill 的框架.

一般形式是,对学生侧,输入只有问题 $x$ 和已生成前缀 $y_{<t}$,对教师侧,额外给一点特权信息 $c$.教师分布写成 $\pi_\theta(\cdot|x,c,y_{<t})$,学生分布写成 $\pi_\theta(\cdot|x,y_{<t})$.损失统一为

$$
\mathcal L_{\pi\text{-Distill}}(\theta) = \sum_t D_{\mathrm{KL}}\left(\pi_\theta(\cdot|x,y_{<t}) \|\, \mathrm{sg}\left[\pi_\theta(\cdot|x,c,y_{<t})\right]\right)
$$

$c$ 可以是参考答案,可以是专家示范,可以是环境反馈,也可以是任何学生部署时看不到、但训练时能拿到的辅助信号.教师侧冻住梯度,学生侧负责把自己往更知情版本的自己拉近.

这个框架的关键在于非对称,训练和推理用的不是同一个条件.推理时学生只有 $x$,训练时教师能看到 $c$.只要 $c$ 确实携带了有助于任务的信息,学生就能通过分布对齐间接学到 $c$ 的好处,而不需要在测试时真的拥有 $c$.

但要注意,不是所有特权信息都适合蒸馏.如果 $c$ 和 $x$ 的关联太绕,学生根本没法从 $x$ 推出 $c$,那教师的优势就传不过去.另外,如果 $c$ 让教师走了和学生完全不同的生成路径,学生学起来会很吃力.好的 $c$ 应该满足两个条件,一是确实提升教师质量,二是学生有能力在没有 $c$ 的情况下复现教师的行为.

### 3.7 MOPD,多个教师怎么教一个学生

前面讲的 OPD  mostly 是一个学生向一个教师学习.但真实场景里,一个模型往往要同时擅长数学,代码,推理,工具调用多个领域.一个教师很难在所有领域都强,于是很自然的想法是,请多个专家,每个负责一个领域,这就是 MOPD.

最朴素的办法是把多个教师的分布加权平均

$$
q_{\mathrm{mix}}(a|s) = \sum_{k=1}^K w_k \, q_k(a|s)
$$

然后学生去最小化 $D_{\mathrm{KL}}(q_{\mathrm{mix}}\|\pi_\theta)$.这个做法直截了当,但有个致命问题,不同教师的偏好方向可能不兼容.数学老师和代码老师教的技巧互相冲突,梯度在参数空间里互相抵消,表现出来就是学了代码忘了数学,学了数学忘了代码.(这不是我吗?)

具体看,假设有两个教师,一个数学教师 $q_{\mathrm{math}}$ 和一个代码教师 $q_{\mathrm{code}}$.在解一道数学题时,数学教师会在中间步骤强调化简,变量替换,而代码教师可能更关注如何把问题转成可执行函数.反过来,在写代码时,数学教师可能坚持写出完整的数学推导,代码教师则只想得到能跑的结果.如果简单把两者加权,学生在两种状态都会被往不同方向拉,梯度互相抵消,学习效率很低.更糟的是,某些 token 位置两种知识都需要,比如一道题既需要几何直觉又需要代数计算,这时单一教师的信号就不够.

所以 MOPD 那类工作真正在解决的,不是怎么蒸一个教师,而是多个教师的信号怎么融合.这里有几个主流方向.

**固定权重** 就是上面的加权平均,简单但不够灵活.它假设每个教师对任何输入贡献固定,显然不成立.

**任务级路由** 让学生先判断当前问题属于哪个领域,再主要听那个领域老师的.可以写成一个软路由

$$
w_k(x) = \mathrm{softmax}(g_\phi(x))_k, \quad q_{\mathrm{mix}}(a|s) = \sum_{k=1}^K w_k(x)\,q_k(a|s)
$$

其中 $g_\phi(x)$ 是一个轻量门控网络,只看问题 $x$ 决定权重.这适合领域边界清晰的情况,比如数学题归数学教师,代码题归代码教师.但边界一旦模糊,比如一道题需要先用代码验证数学猜想,路由就可能失效.

**Per-token 动态加权** 更进一步,让每个 token 位置自己决定听谁.形式变成

$$
q_{\mathrm{mix}}(a_t|s_t) = \sum_{k=1}^K w_k(s_t)\,q_k(a_t|s_t)
$$

权重 $w_k(s_t)$ 依赖于当前状态 $s_t$,也就是问题前缀加已经生成的 token.这样同一个回答里,前半段可能跟数学教师,后半段跟代码教师.比任务级路由灵活,但门控网络也更容易过拟合训练分布.

**门控与蒸馏联合训练** 有些工作不预设路由函数,而是让学生策略和门控网络一起学.学生一方面要拟合混合分布,另一方面自己生成的样本又用来更新门控,让门控学会哪些状态该请哪位教师.联合优化的风险是门控可能偷懒,比如永远只选最强的那个教师,其他教师被闲置.需要加正则,比如熵正则鼓励门控分散

$$
\mathcal L_{\mathrm{ent}} = -\lambda \sum_k w_k \log w_k
$$

或者对 rarely selected 的教师加最小使用比例约束.

**冲突调解还有另一条路**,不是融合分布,而是让学生分别跟每个教师蒸馏出多个专家子模型,再在上层加一个 router 按需调用.这条路已经不是单模型蒸馏,而是 mixture-of-experts 的变体.它的代价是推理时要维护多个子模型,和 MOPD 想在单一学生里压缩多教师知识的初衷不同.

本质上,MOPD 把 OPD 从一师一生扩展到多师一生.它的难点不在蒸馏公式本身,而在教师之间的协调.核心问题可以总结成三个,第一,当前问题或当前 token 到底需要哪位教师.第二,不同教师的 token 分布冲突时,如何在参数空间里避免梯度抵消.第三,训练稳定的门控或路由网络,不让优化被最强的教师垄断.解决好这三个问题,多教师蒸馏才有可能真正提升学生的综合能力.

### 3.8 黑盒蒸馏,拿不到 token 概率怎么办

前面所有方法都有一个隐含前提,能拿到教师的 token 概率.自己的模型当然可以,白盒教师也行.但很多时候这个前提不成立,教师是闭源 API,只返回文本,或者师生 tokenizer 对不齐,logprob 无从比较.这时候分布匹配本身就不成立,只能退一格.

学生照样自己 rollout 保住 on-policy,但教师的文本指导被折算成回答级奖励,用 RL 更新学生.这一节讲黑盒蒸馏的典型做法.

#### 3.8.1 黑盒场景下的核心问题

黑盒蒸馏不是不想匹配分布,而是分布匹配的工具箱被锁了.具体有三种常见情况.

第一,教师是闭源 API,比如 GPT-4、Claude,只返回文本,不提供 logits.第二,教师和学生的 tokenizer 不同,即使 API 给了 token 概率, vocabulary 也对不齐,无法逐 token 算 KL.第三,教师输出的是多模态或结构化结果,比如带图的推导、可执行代码片段,根本不存在一个固定的 token 分布可以拟合.

在这些情况下,蒸馏目标从 $\min D(q\|\pi_\theta)$ 变成 $\max \mathbb E[R(x,y)]$,其中 $y\sim\pi_\theta$,奖励 $R$ 必须由教师文本构造出来.白盒蒸馏里教师是分布,黑盒蒸馏里教师被降级成裁判或评分器.

#### 3.8.2 GAD,训练判别器当奖励

[GAD](https://arxiv.org/abs/2501.17007) 的思路是,既然拿不到教师分布,就训练一个判别器 $D_\phi$ 来模仿教师的偏好.判别器输入题目 $x$ 和完整回答 $y$,输出一个标量分数,分数高意味着教师更认可这个回答.

训练分两步交替.第一步,固定判别器,让学生 $\pi_\theta$ 对一批题目采样若干回答,拿判别器分数当 reward 跑 GRPO,提升自己回答的判别器分数.第二步,固定学生,把同一批学生回答和教师参考回答配对,按教师回答应该得更高分的标签更新判别器,损失用 Bradley-Terry 成对形式

$$
\mathcal L_D = -\log\sigma\left(D_\phi(x,y^T) - D_\phi(x,y^S)\right)
$$

其中 $y^T$ 是教师回答,$y^S$ 是学生回答,$\sigma$ 是 sigmoid.判别器学着给教师回答打更高分,学生学着让自己回答的判别器分更高,两者互相追逐.

这个框架很灵活,但有一个经典风险.判别器分数涨不等于回答质量涨,学生可能找到判别器的盲区,生成一堆看起来分高但实际错误的回答.这跟 reward model 过优化是一个道理.所以 GAD 必须用独立的 verifier 或人工评估来做最终验收,不能只看判别器 loss 收敛.

#### 3.8.3 Rubric OPD,把评分规则显式写出来

Rubric OPD 不走训练判别器的路线,而是把评分标准写成人类可读的文本 rubric.它有两个角色.Rubricator 对照同一道题的师生回答,制定一套带权重的评分项,比如步骤是否正确、是否使用指定定理、最终答案是否匹配.Verifier 则按这套 rubric 逐项盲评学生回答.

第 $i$ 条学生回答的奖励写成加权通过率

$$
r_i = \frac{\sum_k w_k v_{i,k}}{\sum_k w_k}
$$

$v_{i,k}\in\{0,1\}$ 表示第 $k$ 项是否通过,$w_k$ 是 Rubricator 给该项的权重.同一轮同一道题的所有回答共用同一套 rubric,否则不同回答按不同标准打分,GRPO 的组内优势就失去共同尺度.

Rubric OPD 的好处是可解释性强,人能看懂模型为什么得分高或低,也方便迭代评分标准.坏处是 rubric 本身的 bias 会直接传给学生.如果 Rubricator 漏掉了关键评分项,Verifier 就永远评不到,学生也就永远学不到.此外,Verifier 通常是另一个 LLM 调用,成本比白盒 KL 高不少.

## 4. 这段历史真正的 Punchline

回看来时路,每一代方法都是将前一代方法的假设或者隐含假设推翻,然后解决.

BC 假设专家数据覆盖了部署时会遇到的所有状态.一旦轨迹变长,学生就会走到训练分布之外,错误像滚雪球一样放大.DAgger 发现,只要让学生在 rollout 中问教师,就能把二次误差降到线性.但它仍然困在一个前提里,学生只能学到教师会的东西.

RL 假设这个前提不存在.它不再依赖专家演示,而是让学生自己探索,用环境的 reward 判断好坏.REINFORCE、Actor-Critic、PPO、GRPO,一路上都在解决同一个问题,信用分配.末端 reward 太稀疏,就加 Critic；Critic 太难训,就用组内相对分；探索太野,就上 KL 约束.但 RL 的低带宽信号始终有一个瓶颈,它知道终点好不好,却很难说清楚中间哪一步该往哪走.

于是 Teacher 又被请回来了.这次不是回到 BC,而是把 Teacher 的高带宽信号嫁接到 RL 的 on-policy 骨架上.OPD 让学生在真实会走到的状态上问 Teacher,让 Teacher 的分布指导学生每一步的生成.OPSD、SDFT、SDPO 用学生加特权信息造出教师,MOPD 重点解决多个教师的冲突,黑盒蒸馏则在拿不到 logits 时把文本反馈转成奖励.它们本质上都在回答同一个问题,on-policy 训练里,教师信号可以是什么形式,以及当完美外部教师不可得时,还能用什么信号替代它.

回头看,从 BC 到 RL 再到 OPD,Teacher 和 Reward 逐渐从对立走向统一,(马克思诚不欺我).你中有我,我中有你,(天下事坏就坏在这里?)

把目光投向其他领域,往往看起来对立的方法到最后都会被统一起来.因为既然两派人马能吵得不可开交,那这两个流派一定是各有千秋,谁也说服不了谁,最后一定会被某种更高层的框架统一起来.

所以这条线的终点不是 Teacher 取代 RL,也不是 RL 取代 Teacher,而是两者各司其职.Teacher 提供路径层面的信息,告诉别人会怎么走；Reward 提供目标层面的信息,告诉这样走到底好不好.一个给导航,一个给目的地.

成熟的系统不会二选一.它会用 Imitation 做 guidance,用 RL 做 autonomy.高带宽的 Teacher 信号让学习起步快、探索方向对；低带宽但目标对齐的 Reward 防止学生掉进 Teacher 的坏习惯或分布盲区.这也是为什么,即使 reward 已经能判断答案对错,我们仍然需要把 Teacher 请回来.
