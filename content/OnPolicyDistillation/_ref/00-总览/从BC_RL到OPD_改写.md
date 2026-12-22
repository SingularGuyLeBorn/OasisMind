第y

从 Astra 发布到最近一周 Fable 5.2 一键生成 3A 大作, 还有 Google 疑似跑通 RSI, 每天都在深深地震惊瘫坐中. 人跟着浮躁起来, 学习效率直线下降, 下班也不想看大模型的东西了, 只想打开手机玩游戏, 连小红书刷到 LLM 论文相关的东西都少了. 正好整理整理吃灰的收藏夹, 翻出一条很有意思的线.

OPD 离 [TML](https://thinkingmachines.ai/blog/on-policy-distillation/) 那篇引爆社区的博客已经一年多了, 算法也在收敛. 我没参与其中, 但回头看这段演进挺有意思: 看大家发出来的方案, 顺着他们的思路想一个领域内的问题是怎么被解决的, 那种天才般的奇思妙想, 比模型更让我震惊瘫坐.

那就从头讲讲, OPD 到底解决了什么, 跟前面那些领域有什么关系, 又是怎么走到现在的.

---

## 1. 行为克隆 (BC) 与级联崩盘

OPD 就是学生学习老师, 最自然的想法是 BC (Behavior Cloning): 老师干啥我干啥, 照着学就行.

假设专家策略是 $\pi_{E}(a|s)$, 我先拿一批状态 $s$ 让老师回答下一步做什么, 整理成专家数据 $\mathcal{D}_{E}=\{(s_i, a_i)\}$, 然后最大化这批数据下的对数似然 (等价于最小化负对数似然; 后文统一约定, $\mathcal{L}$ 表示要**最小化**的损失, $J$ 表示要**最大化**的目标):

$$
\mathcal L_{\text{BC}}(\theta) = -\frac{1}{N}\sum_{i=1}^{N}\log\pi_{\theta}(a_{i}|s_{i})
$$

动作如果是文本 token, 这就是我们天天见到的 SFT 损失: 把每条回答 $(x,y)$ 拆成 $T$ 个 $(s_t, a_t)$ 对, $s_t=(x, y_{<t})$, $a_t=y_t$, 目标还是最小化负对数似然, 只是多了一层时间步求和 $\sum_t$.

LLM 的 SFT, 本质上就是大规模的 Behavior Cloning.

### 1.1 从 BC 到 SFT

多说几句. BC 里每个状态只对应一个动作; SFT 里则默认每个 token 同等重要, 而且教师回答里的每个 token 都是最优动作, 即使中间有些只是语气词或格式符号, 也被硬背下来.

这在简单任务上问题不大, 复杂任务里就会全面暴露:

* 数学推理: 教师先写了一段错误思路, 后来才改过来, SFT 照样把错误思路当专家动作学, 只要它出现在教师数据里, loss 就会逼着模型模仿;
* 代码生成: 变量的随意命名, 奇怪的注释风格甚至缩进习惯也一并被克隆. 学生学到教师的一身坏习惯, 根子全在这里.

还有个更容易被忽略的问题: SFT 假设教师数据覆盖了学生部署时会遇到的所有状态. 测试时的问题格式, 长度, 中间状态跟训练数据稍有不同, 模型就可能进入分布外, 然后重复 BC 的级联崩盘 (Compounding Error).

所以 SFT 形式简单, 训练稳定, 但继承了 BC 的所有限制. 它适合用来 kick-start 一个模型, 让模型先学会大致怎么说人话, 但不可能单靠它把模型推到超越教师. 这也是后面 RL 和 OPD 要进来的原因, 不能光靠死记硬背, 必须引入自主优化机制.

### 1.2 分布偏移与 DAgger

BC 用起来简单, 但它有个要命的内伤: 训练分布和部署分布不一致 (Distribution Shift).

在 SFT 里大家常挂在嘴边的训推不一致 (注意不是推理框架和训练框架算子精度差异导致的那种, 那是另一个坑), 往深了挖指的就是暴露偏差 (Exposure Bias):

* 训练时 (Teacher Forcing 喂饭): 算第 $t$ 步的 loss, 前面吃的前缀 $y_{<t}$ 全是数据集里的标准答案. 模型就算前一步猜错了, 下一步立刻被强行纠正, 看到的数据永远是现成的标准答案;
* 部署/推理时 (独自面对世界): 模型必须自回归生成, 第 $t$ 步吃的前缀完全是自己上一秒拉出来的产物. 一旦第 1 步稍微走偏一点, 输入就进入了训练集从未出现过的状态, 模型当场抓瞎, 后面步步错.

专家回答一道题不是一步结束, 而是一串动作链. 学生只学到了 $s_t \to a_t$ 的局部映射:

* 训练时: 看到的状态来自专家 $d_{\pi_E}$;
* 部署时: 看到的状态来自自己 $d_{\pi_\theta}$.

两者一旦不同, 轨迹只要走到 $s_1'$ 而训练数据里没有 $(s_1', \cdot)$, 模型只能乱猜, 下一步继续偏, 错误如滚雪球般失控. 这就是经典的 Distribution Shift 和 Compounding Error. 加上推理时为了多样性开个 Temperature, 算子量化掉点精度, 这种训推不一致在长序列生成里会被成倍放大.

设每步出错率约 $\epsilon$, 长度 $T$ 的轨迹全程不犯错的概率是 $(1-\epsilon)^T$. 每步 99% 正确听着很稳, 但 500 步之后:

$$
0.99^{500} \approx 0.0066
$$

基本必崩. 上学的时候也出现过这种情况: 一道大题明明老师讲的每一步都记住了, 训练 loss 无比低, 但考试自己做的时候只要错一步, 后面咋也对不上, 直接导致全面崩盘.

处理方式也很直接: 既然只在教师的分布上学不行, 那就拿学生自己的状态 $s$ 去问教师动作 $a$ 该怎么做. 这就是经典的 [DAgger](https://arxiv.org/abs/1011.0686) (Ross, Gordon 和 Bagnell, 2011): 学生每做一步都问教师下一步怎么走, 把 rollout 出来的真实状态加进训练集, 训练分布逐渐贴近 $d_{\pi_\theta}$.

论文里有个误差分析很漂亮:

* 学生单步错误率仍为 $\epsilon$ 时, 普通 BC 在第 $t$ 步已经以约 $t\epsilon$ 的概率偏离专家轨迹, 一旦偏离就进入没见过的分布, $T$ 步累积误差约 $O(\epsilon T^2)$;
* DAgger 因为始终在学生自己的分布上纠错, 每步错误率不再被偏离放大, 累积误差降到了线性 $O(\epsilon T)$.

从二次方到线性, 数学上的优势就这么简单.

这个思想非常重要. 十几年以后, 它会以一种非常熟悉的形式重新出现在 On-Policy Distillation 里.

### 1.3 模仿的死胡同

学生学得再像, 上限也受限于教师自身水平.

就算 loss 降低到 0 (何况根本不可能, 这tm叫过拟合), 也只是得到了一个跟教师能力一样的学生而已...

更麻烦的是, 这个教师本身就有偏, 学出来的学生可能只是形似. 就像你高中的数学大神, 解题过程里, 答案是对的, 但是过程可能写错, 字很难看, 步骤顺序一塌糊涂 (还不写解), 难道都要照单全收学过来吗? 何况在真实复杂任务中, 大模型教师给的答案也不一定都对, loss 降到 0 就会把教师这些坏习惯全继承下来, 那这就不是我们想要的了.

后面的方案是引入强化学习 (RL).

---

## 2. 强化学习 (RL) 的优化与代价

RL 不让学生模仿教师, 而是直接优化自己 rollout 出来的轨迹的期望回报:

$$
\max_\theta \mathbb E_{\tau \sim \pi_\theta} [R(\tau)]
$$

Reward 是这里最关键的 tradeoff. 数学, 代码这种有 golden verifier 的领域, 末端 reward 很香: tests 全过了给 1, 挂了一个给 0. 但代价是信号极度稀疏, 几百步推理算不清中间哪一步贡献了什么.

换成 reward model (RM) 打分能稠密一些, 代价是模型本身有偏, 而且训起来很贵, PPO 又特别擅长找到盲区刷分. 整个大模型 RL 的发展基本就在这两端之间来回摆: 怎么让信号更稠密, 同时别引入太大偏差.

### 2.1 REINFORCE 与整条轨迹的高方差

最早的策略梯度方法 [REINFORCE](https://link.springer.com/article/10.1007/BF00992696) 直接优化期望回报, 梯度是:

$$
\nabla_\theta J(\theta) = \mathbb E_{\tau \sim \pi_\theta}\left[R(\tau) \sum_{t=0}^T \nabla_\theta \log \pi_\theta(a_t|s_t)\right]
$$

采一条 traj, 如果最后 $R(\tau)$ 高, 就把这条 traj 里所有动作的概率都往上提; 如果低, 都往下压. (连坐说是)

理论上无偏, 但方差直接爆炸. $R(\tau)$ 通常是一个 0 或 1 的随机变量, 它会把 300 步的梯度一起放大, 方差直接就飞到天上去了. 两条几乎一模一样的 traj, 可能就因为最后某一步采样不同, 一个 $R=1$ 一个 $R=0$, 给出完全相反的梯度反向对冲.

### 2.2 Baseline 与 Actor-Critic

为了降方差, 自然引入 baseline $b(s_t)$: 它只依赖状态, 不依赖动作, 所以在期望层面上不改变梯度方向 (概率分布梯度的积分恒为零). 放到时间步求和 $\sum_t$ 里面, 把每一步的权重 $R(\tau)$ 换成 $R(\tau) - b(s_t)$, 方差就大幅下来了. (如果中间步骤也有即时奖励, 这里通常只取第 $t$ 步之后的未来累计回报 $G_t$, 因为过去的奖励和当前动作无关; 只有末端奖励时 $G_t = R(\tau)$.)

baseline 通常用价值网络 $V(s_t)$ 估计, 也就是预测从 $s_t$ 开始按当前策略继续走期望能拿多少回报. 再定义优势函数 Advantage:

$$
A_t = Q(s_t, a_t) - V(s_t)
$$

$A_t > 0$ 说明这个动作比平均水平好, 提高概率; 小于 0 说明比平均水平差, 压下去. Actor 选动作, Critic 打分, 这就是 Actor-Critic. 后面 A2C, A3C, SAC 那些变体都是这套思路, 差别在采样和探索的实现细节. DDPG, TD3 是连续动作空间的算法, 面向机器人控制这类任务; 大模型每个 step 选的是离散 token, 跟 OPD 关系不大, 这里就不展开了.

### 2.3 GAE 与 PPO

#### 2.3.1 GAE 分摊信用

有了 Critic 之后, 下一个问题是 $A_t$ 怎么算. 最直接的是用单条轨迹的蒙特卡洛回报减去 $V$ (能不能来点19世纪以后的数学啊) 无偏但方差依然很大. [GAE](https://arxiv.org/abs/1506.02438) 用时序差分 (TD) 残差做指数加权平均:

$$
A_t^{\mathrm{GAE}} = \sum_{l=0}^{\infty} (\gamma\lambda)^l \delta_{t+l}, \qquad \delta_t = r_t + \gamma V(s_{t+1}) - V(s_t)
$$

(对于有限长度 $T$ 的文本轨迹, 求和到终点 $T-t$ 截断即可.)

* $\lambda=0$ 时只看眼前一步 TD, 方差小但高度依赖 $V$ 的准确度, 偏差大;
* $\lambda=1$ 时中间的 $V$ 项会两两抵消, 严格化简为整条轨迹的折扣蒙特卡洛回报减去 $V(s_t)$, 无偏但方差大.

GAE 让模型在长序列上拥有了一个可以在方差和偏差之间灵活微调的 Advantage 估计, 后来成了大模型 RLHF 的默认组件.

#### 2.3.2 PPO 一阶截断

PPO 之前, [TRPO](https://arxiv.org/abs/1502.05477) 先提出信赖域 (Trust Region): 限制每次更新后新旧策略的 KL 散度不超过一个小量, 在这个安全区域内最大化优势, 防止单次更新步子迈太大把优化直接推崩. 但 TRPO 要解带约束的二阶近似优化 (涉及 KL 散度的 Hessian / Fisher 信息矩阵, 就算用共轭梯度和线搜索绕开显式求逆, 开销还是很大). 在大模型时代, 多跑一次 $V(s_t)$ 已经心在滴血, 真搞不动了, 然后真神降临了.

这个二阶优化太麻烦, 那干脆不要了. 定义重要性采样比 (这里也是我觉得最天才的地方, 反正它 work 了, 我现在也不明白它为什么 work):

$$
\rho_t = \frac{\pi_\theta(a_t|s_t)}{\pi_{\theta_{\mathrm{old}}}(a_t|s_t)}
$$

[PPO](https://arxiv.org/abs/1707.06347) 只让 $\rho_t$ 在 $[1-\epsilon, 1+\epsilon]$ 内发挥作用, 超出区间直接掐死截断梯度, 不玩什么花里胡哨的:

$$
J^{\mathrm{CLIP}}(\theta) = \mathbb E_t\left[\min\left(\rho_t A_t, \mathrm{clip}(\rho_t, 1-\epsilon, 1+\epsilon) A_t\right)\right]
$$

(原论文习惯记作 $L^{\mathrm{CLIP}}$, 注意这里是要**最大化**的代理目标.)

为什么 clip 有效? 直观上说白了: 当好动作 ($A_t > 0$) 的概率已经被推得太高, 或者坏动作 ($A_t < 0$) 已经被打得太低时, 梯度直接归零拒绝继续盲推. 它用一阶截断极其粗糙地模拟了信赖域思想. 但至于这里在高维离散空间为什么 clip 依然这么皮实抗造, 我也不懂. 正在看 [Pieter Abbeel](https://www.youtube.com/@PieterAbbeel) 的课, 听 Ryan 说 34 节看完能略懂.

Schulman 等人 2017 年那篇论文其实给了两种并行方案: PPO-Clip 和对旧策略 $\pi_{\theta_{\mathrm{old}}}$ 加自适应 KL 惩罚的 PPO-Penalty; 到了大模型 RLHF 时代, 大家把 GAE, PPO-Clip 以及**对参考策略 $\pi_{\mathrm{ref}}$ 的 KL 约束**拼在了一起, 成了最经典的方案. KL 那一项下一节单独说.

### 2.4 Reward Hacking 与 KL 约束

Reward Hacking 是 RLHF 里绕不开的噩梦. Reward model 不是任务本身, 只是人类偏好的一个近似, 这个近似一定会有致命盲区.

* 长度偏差 (Length Bias): 最经典的问题. 如果训练偏好数据里长回答本来就更容易被标为更好 (AB 两个回答差不多我肯定选长的那个更好...) RM 会学会给长度打高分, 这很隐蔽, 哪怕内容没更有用. 策略很快就会发现, 把简单问题绕来绕去说 500 字, 核心信息没增加, 分数能涨上去, 那还等啥? 狠狠输出废话就行了;
* 格式偏差: RM 可能偏爱某种开头或排版, 策略就每次都用这个固定套路模板, 内容空洞但分数高, 天天稳稳接住你的情绪;
* 代码隐蔽作弊: 模型偶然发现某个无关的 print 或某种特定的 try-catch 能让 reward 上涨, 就每次都用这个 trick, 问题没真正解决, 只是钻了 reward 的空子.

RM 的偏好数据覆盖有限, 数据密集区打分合理, 分布外就开始瞎猜. PPO 专长就是化身探针, 精准找到这些瞎猜区域把分数刷上去, 这就是 over-optimization. 优化得越久, 策略离真实人类偏好越远, 只是越来越会骗 RM.

对付 reward hacking 最直接的办法, 是限制策略不要离 reference policy 太远:

$$
J(\theta) = \mathbb E_{\tau \sim \pi_\theta}[R(\tau)] - \beta D_{\mathrm{KL}}(\pi_\theta\|\pi_{\mathrm{ref}})
$$

$\beta$ 是松紧带:

* 拽得太大: 策略被紧紧拉在 $\pi_{\mathrm{ref}}$ 附近, 不容易跑偏但探索空间受限, 学不到新东西;
* 放得太小: 探索范围大, 但分分钟跑飞引发 reward hacking.

$\pi_{\mathrm{ref}}$ 通常是 SFT 后的模型. 它不完美, 但大致在人类正常表达分布内. 用 KL 约束把它限制住, 相当于说: 允许你在规则内利用 reward 信号求精, 但不许跑到基准模型给出的分布之外去. 这也是 RLHF 始终无法甩开 SFT 模型的原因, 没有这个约束, RL 会把优化目标推向极端.

### 2.5 绕开难训的 Critic

在大模型场景下, $V(s_t)$ 实在太难训了: 数学上它就是从当前前缀继续生成的期望总回报, 定义本身没毛病, 但状态是前面成百上千个 token 构成的长上下文, 状态空间巨大, 回报又只在末尾才给, 同一个前缀后面方差极高, 实际训练里根本拟合不准. 能不能直接绕开它?

#### 2.5.1 DPO 离线对齐

既然价值网络难训, Reward Model 也有偏差, DPO 干脆连 RM 都不训了, 也不做在线采样, 直接拿偏好数据一步走到策略更新.

在带 KL 约束的强化学习框架下, 最优策略 $\pi^*(y|x)$ 和奖励函数 $r(x,y)$ 之间有一个闭式对应关系:

$$
r(x,y) = \beta \log \frac{\pi^*(y|x)}{\pi_{\mathrm{ref}}(y|x)} + \beta \log Z(x)
$$

这里的 $Z(x)$ 是归一化配分函数, 直接算基本算不动. [DPO](https://arxiv.org/abs/2305.18290) 把这个式子直接代进经典的 Bradley-Terry 偏好模型 $P(y_w \succ y_l | x) = \sigma(r(x,y_w) - r(x,y_l))$ 里, 那个最难算的 $Z(x)$ 在两项相减时刚好被完全抵消掉了.

最终的优化目标直接变成了针对成对数据的二元交叉熵损失:

$$
\mathcal L_{\mathrm{DPO}}(\theta) = -\mathbb E_{(x,y_w,y_l)}\left[\log \sigma\left(\beta \log\frac{\pi_\theta(y_w|x)}{\pi_{\mathrm{ref}}(y_w|x)} - \beta \log\frac{\pi_\theta(y_l|x)}{\pi_{\mathrm{ref}}(y_l|x)}\right)\right]
$$

这一步直接把原本复杂的流程拆解成了单步离线训练:

1. 不再需要训练和维护独立的 RM (和 Critic), 显存和训练流程省事很多;
2. 训练全程不需要模型在线自回归 rollout 生成文本, 训练吞吐量跟普通 SFT 几乎一样快且稳定;
3. 隐式利用了参考策略 $\pi_{\mathrm{ref}}$ 作为约束, 避免了策略跑偏.

当然代价也很明确: 它是完全静态的离线算法, 吃不到模型在探索过程中遇到的新状态, 而且面对数学推理和长代码这种需要多步推导的任务, 这种序列级的偏好对打分完全无法做细粒度的 token 信用分配.

#### 2.5.2 GRPO 组内相对优势

[GRPO](https://arxiv.org/abs/2402.03300) 保留在线 rollout 和 PPO 的框架, 但彻底砍掉了 Critic.

为什么 $V$ 难训? 在 Atari 或机器人控制里, 状态是图像或传感器读数, 价值函数有明确物理含义; 但在 LLM 里, 状态是前面的长上下文, $V(s_t)$ 要问的是从这个上下文继续生成期望总 reward 是多少, 同一个前缀可能走向完全不同的结局, 奖励还只在最后才给. 实际训练中 $V$ 经常估不准, 反而把优势 $A_t$ 带偏, 让策略更新极不稳定.

GRPO 说, 既然 $V$ 训不准, 那干脆不训了! 同一个 prompt 采样一组 $G$ 条完整回答, 全部交给环境或 verifier 打分, 得到 $\{r_1, r_2, \dots, r_G\}$, 再用组内的均值和方差归一化:

$$
A_i = \frac{r_i - \mathrm{mean}(r_{\mathrm{group}})}{\mathrm{std}(r_{\mathrm{group}})}
$$

这个优势不需要知道全局绝对价值, 只要知道这条回答比同组兄弟好多少:

* 一组里大多数都错了, 一条部分做对的也能拿正优势;
* 全做对了, 那条稍微差一点的就是负优势.

对每条回答里的每个 token 还是用 clip 限制重要性采样比, 再加对参考策略的 KL 惩罚:

$$
J_{\mathrm{GRPO}}(\theta) = \mathbb E\left[\frac{1}{G}\sum_{i=1}^G \frac{1}{|y_i|}\sum_{t=1}^{|y_i|} \min\left(\rho_{i,t} A_i, \mathrm{clip}(\rho_{i,t}, 1-\epsilon, 1+\epsilon) A_i\right) - \beta D_{\mathrm{KL}}(\pi_\theta\|\pi_{\mathrm{ref}})\right]
$$

其中 $\rho_{i,t} = \frac{\pi_\theta(y_{i,t}|x, y_{i,<t})}{\pi_{\theta_{\mathrm{old}}}(y_{i,t}|x, y_{i,<t})}$ 是第 $i$ 条回答第 $t$ 个 token 的重要性采样比, $\frac{1}{|y_i|}$ 用来按回答长度做平均 (后来 DAPO, Dr.GRPO 这些变种有一半都在改这里的归一化方式). 实际代码里 $D_{\mathrm{KL}}$ 也常按 token 用无偏估计器展开来算.

但请注意最致命的区别: 同一个回答里的所有 token 共享同一个标量 $A_i$. 这是 GRPO 和 PPO 极大的区别: PPO 的 $A_t$ 是 token 级的, GRPO 是 sequence 级的. (还衍生出后面一大堆 GSPO, DAPO 等变种)

这在数学和代码的单轮推理任务上非常有效, 奖励明确 (答案对不对, 代码过不过测试), 回答长度相对可控, 组内比较稳定.

但换成长程 Agent 任务, GRPO 的三个前提全部被打破:

1. 采样成本暴增: rollout 要足够多才稳定, 长轨迹在显存和时间上贵到采不动;
2. 长度不可比: 子轨迹长度要可比, Agent 探索路径长短差异巨大;
3. 信用粗暴抹平: 终端 reward 无法代表整条轨迹, 写代码时一个微小变量名笔误可能一票否决全篇, 或者一个偶然的 hack 刚好碰巧通过了用例, 整组信号直接被污染.

所以 Agent 时代很多人又把 PPO 和 Critic 请了回来. 不是 GRPO 错了, 是它的前提在长程复杂场景不存在了.

### 2.6 Teacher 带宽与 Reward 对齐的权衡

绕回来看, 两边其实刚好相反:

* Teacher 这一侧: 信息带宽极高. 光是单 token 的硬标签 (SFT 里的 one-hot), 信息量上限就有 $\log_2|V|$ bit (比如 128k 词表约 17 bit); 如果还能拿到白盒 Teacher 的概率分布, 每一步给的更是整个 $|V|$ 维词表上的连续分布向量, 哪怕只取学生采样出来的那个 token 的 log-prob, 整条 $T$ 步轨迹也有 $O(T)$ 个稠密反馈. 这就是纯 RL 烧卡, BC 冷启动极快的底层原因. 但缺点是: Teacher 教的是自己的主观行为, 偏好, 坏习惯一股脑灌过来, 分布还容易跟学生对不上;
* Reward 这一侧: 信号稀疏得可怜 (往往整条轨迹就一个 0 或 1, 最多 1 bit), 但它有一点是 Teacher 永远给不了的——绝对的目标对齐. 测试全过就是全过, 不存在老师觉得过了和真的过了之间的缝隙.

Reward 知道方向但说不清路径, Teacher 说清路径但可能指错方向. 既然两边缺陷正好互补, 能不能把它们捏在一起?

OPD 就是冲着这个来的.

---

## 3. 从经典蒸馏走向在线策略蒸馏 (OPD)

2025 年 10 月, [TML](https://thinkingmachines.ai/blog/on-policy-distillation/) 发了那篇讲 OPD 的博客, 一下把这件事推成了热点. 其实学术上更早就有 GKD (2023), [Qwen3](https://arxiv.org/abs/2505.09388) (2025 年 5 月) 也已经把它写进了技术报告, 但 TML 这篇确实让社区彻底炸开了锅. 之后半年多, OPSD, SDFT, SDPO, MOPD, G-OPD 等一堆工作密集冒出来, 各家模型报告里也越来越常见到它.

我第一次看到 OPD 的时候, 又是 on policy 又是 distill 的, 很奇怪, 似乎跟 RL 有关系但是不知道什么关系. 蒸馏这个词之前没细想过, 正好从这里理清楚.

### 3.1 经典知识蒸馏

SFT 和 BC 里, Teacher 只告诉学生正确 token 是哪一个 (硬标签). 一个白盒 Teacher Model 能告诉你整个词表分布 $q(a|s)$: A 多少分, B 多少分, C 多少分.

这比硬标签信息量大得多. [Hinton 等人 (2015)](https://arxiv.org/abs/1503.02531) 把分布里非答案类别的相对概率叫暗知识 (Dark Knowledge): 学生学到的不只是 A 对, 还有“A 最对, B 有点沾边, C 和 D 基本离谱”这种类别间的远近关系.

学分布就是优化两个分布之间的散度. 经典 KD 用 Forward KL:

$$
D_{\mathrm{KL}}(q\|\pi_\theta) = \sum_a q(a|s) \log \frac{q(a|s)}{\pi_\theta(a|s)}
$$

它是 mode-covering 的: 只要 $q(a|s) > 0$ 而学生敢让 $\pi_\theta(a|s) \to 0$, 损失就趋于无穷, Teacher 分布里有的模式学生全得硬着头皮覆盖. 问题是 Teacher 是超大模型, 长尾 token 上也有微弱概率, 小容量学生没法精确拟合, 只能把概率摊平. 训练时损失平均下来挺低, 生成采样时却容易抽中毫无意义的烂 token.

因为 Teacher 往往很自信, 正常 softmax ($T=1$) 会把非答案类别的概率全压在接近 0 的角落里, 梯度几乎看不见它们. Hinton 2015 年那篇论文用温度 $T$ 软化 softmax:

$$
q_i = \frac{\exp(z_i/T)}{\sum_j \exp(z_j/T)}
$$

举个具体的数: 假设四个候选的原始 logit 是 $z = [8, 3, 1, 0]$.

* $T=1$ 时, softmax 出来是 A `0.9921`, B `0.0067`, C `0.0009`, D `0.0003`. 第二名 B 和第三名 C 的概率差只有 `0.0058`, 几乎贴着 0 躺平;
* 把温度抬到 $T=4$, 分布变成 A `0.63`, B `0.18`, C `0.11`, D `0.08`. 相对次序一点没变, 但尾部概率被整体抬了起来, B 和 C 的概率差从 `0.0058` 拉到了 `0.07` (涨了 12 倍多), 相对头部 A 的存在感强得多, 梯度终于能把这层关系传给学生 (训练时通常再把蒸馏 loss 乘个 $T^2$ 补回梯度尺度).

到了文本生成领域, [SeqKD](https://arxiv.org/abs/1606.07947) 觉得逐 token 对齐分布太贵, 干脆让 Teacher 直接生成一批文本, 学生拿这批文本当训练集做普通 SFT. 这其实就是 Teacher 样本上的 BC, 状态分布完全是 Teacher 的, 把 distribution shift 原样继承了.

[MiniLLM](https://arxiv.org/abs/2306.08543) 反过来换用 Reverse KL. 在单个时间步上写成:

$$
D_{\mathrm{KL}}(\pi_\theta\|q) = \sum_a \pi_\theta(a|s) \log \frac{\pi_\theta(a|s)}{q(a|s)}
$$

它是 mode-seeking 的: 学生压了高概率的地方必须是 Teacher 概率也高的地方, 否则惩罚极大; 学生没覆盖的地方前面乘着个 $\pi_\theta \approx 0$, 几乎零惩罚. 所以学生只挑 Teacher 概率最高的确定性模式学, 放弃长尾, 生成更稳.

这里有个容易搞混的细节: 如果前缀 $s_t$ 已经固定, 上面这种**单步 token 级** Reverse KL 只是有限词表上的求和, 本身可以直接反向传播求导; 真正让 MiniLLM 必须借道策略梯度的, 是它优化的**序列级** Reverse KL $D_{\mathrm{KL}}(\pi_\theta(y|x) \| q(y|x))$——因为整条前缀 $y_{<t}$ 本身是从 $\pi_\theta$ 里采样出来的, 采样过程不可导.

[GKD](https://arxiv.org/abs/2306.13649) 则问了最关键的一句: 散度为什么非要在 Teacher 的数据上算?
在学生自己采样出来的序列上算行不行? 学生 rollout, 教师打分, 在学生走出的状态上就地纠偏. 这就是 DAgger 的分布版本.

回头看, 每一步都在拆掉一个前提: KD 拆掉“硬标签够用”这个前提, SeqKD 拆掉“必须逐 token 对齐”这个前提, MiniLLM 拆掉“散度方向无所谓”这个前提, GKD 拆掉“必须在 Teacher 的数据上算”这个前提. 拆完, 离 OPD 只剩一层窗户纸.

### 3.2 朴素 OPD 的结构

传统蒸馏又撞上了 BC 的老问题: Teacher 自己 rollout 出轨迹 $\tau_T$, 学生只在 Teacher 的轨迹上学 ($s \sim d_q$); 可学生真正上线自回归时访问的是自己走出来的状态 ($s \sim d_{\pi_\theta}$). 两者不等, Distribution Shift 又回来了.

解法也就顺理成章: 别只让 Teacher 在自己的轨迹上教, 让学生自己去交互. 学生 $\pi_\theta$ 先自己生成, 在自己真正踩到的状态 $s_t$ 上调用 Teacher $q(\cdot|s_t)$, 让教师在学生真实的历史前缀上给反馈.

还是 DAgger 那一套, 但同时拿到了两样东西: RL 的 On-Policy 真实状态覆盖, 以及蒸馏的高带宽分布信号. 省卡挺明显的——比如 [Qwen3](https://arxiv.org/abs/2505.09388) 技术报告里对 `Qwen3-8B` 做 Strong-to-Weak 蒸馏, 从同一个 off-policy 蒸馏 checkpoint 出发, 后面接 OPD 只花了 RL 约 1/10 的 GPU 时间 (1,800 vs. 17,920 GPU hours), AIME'24 反而更高 (74.4% vs. 67.6%).

结构定了, 接下来怎么拿教师的反馈去更新学生?

#### 路线 1: 全分布对齐 (GKD-style)

最直接的做法, 是把 Teacher 在学生状态上的整个词表分布当监督目标. 以 Forward KL 为例:

$$
\mathcal L_{\mathrm{KD}}(\theta) = \mathbb E_{s_t\sim d_{\pi_\theta}}\left[D_{\mathrm{KL}}\left(q(\cdot|s_t)\|\pi_\theta(\cdot|s_t)\right)\right]
$$

(括号里的散度也可以换成 Reverse KL 或 JSD, 固定当前前缀 $s_t$ 直接对 $\pi_\theta(\cdot|s_t)$ 求导, 不把梯度回传过采样步骤.) 和经典 KD 唯一的区别就在期望下面的状态分布: $s_t$ 来自学生自己的 rollout, 不再是静态数据集. 好处是监督密, 方差低, 一次 Teacher forward 给出整个词表 $|V|$ 的分布; 代价是显存和通信开销大, 要传整张词表的 logits.

#### 路线 2: 基于优势的采样更新 (PG-style)

不想传全词表的话, 可以只在学生自己采样出来的那个动作 $a_t \sim \pi_\theta(\cdot|s_t)$ 上, 算一个 Teacher 和 Student 的对数概率差当虚拟优势:

$$
A_t^T = \log q(a_t|s_t) - \log \pi_\theta(a_t|s_t)
$$

套进策略梯度损失里更新:

$$
\mathcal L_{\mathrm{OPD\text{-}PG}}(\theta) = -\mathbb E_{s_t \sim d_{\pi_\theta},\, a_t \sim \pi_\theta(\cdot|s_t)}\left[\mathrm{sg}\!\left(A_t^T\right) \log \pi_\theta(a_t|s_t)\right]
$$

这里顺带说清两个容易算错的点. 第一, 这种写法其实对应 **Reverse KL** 方向: 固定 $s_t$ 对单步 $D_{\mathrm{KL}}(\pi_\theta(\cdot|s_t) \| q(\cdot|s_t))$ 求导, 因为 $\mathbb E_{a_t \sim \pi_\theta}[\nabla_\theta \log \pi_\theta(a_t|s_t)] = 0$, 梯度刚好等于 $\mathbb E[(\log \pi_\theta - \log q)\nabla_\theta \log \pi_\theta]$, 和 $\mathcal L_{\mathrm{OPD\text{-}PG}}$ 一样. 第二, Stop Gradient ($\mathrm{sg}$) 要包住**整个 $A_t^T$**, 不只是冻住 Teacher $q$, 连里面的 $\log \pi_\theta$ 也得截断, 不然直接求导会多出一项 $\log \pi_\theta \nabla_\theta \log \pi_\theta$.

大家实际训的时候更喜欢第二种: 教师只需要返回学生已采样 token 的逐位置 log-prob (每个位置一个标量, 不用传几十万维的完整 logits), 而且 $A_t^T$ 长得和 PPO/GRPO 的 advantage 一模一样, 直接塞进现成的 RL 框架就能跑.

---

> 不过, 朴素 OPD 默认你手里有个随叫随到的外部强教师. 但现实里顶尖模型又贵又难调, 或者根本不存在一个更强的教师 (比如你训的本来就是手头最强的那一个), 哪来的老师?
> 那就自己教自己: 给模型塞一点**特权信息 (Privileged Information)**, 让多看了一点东西的自己, 去教什么都没看到的自己.

---

### 3.3 OPSD: 用参考答案当特权信息

[OPSD](https://arxiv.org/abs/2601.18734) (*Self-Distilled Reasoner*, Zhao et al., 2026) 的思路很简单: 同一个模型前向跑两遍, 我教我自己.

* 学生分支 (闭卷): 只看原始问题 $x$, 自回归生成回答 $y$;
* 教师分支 (开卷): 同一套参数, 但 prompt 里多塞了参考答案或验证过的解题过程 $c$, 沿着学生闭卷生成的同一条前缀 $y_{<t}$, 算带参考答案条件下的分布;
* 对齐损失: 沿着学生轨迹逐 token 对齐两个分布, 教师侧加 stop gradient 冻住. 以全词表散度 $D$ 来写:

$$
\mathcal L_{\mathrm{OPSD}}(\theta) = \sum_t D\left(\mathrm{sg}\left[\pi_\theta(\cdot|x,c,y_{<t})\right],\, \pi_\theta(\cdot|x,y_{<t})\right)
$$

(注: OPSD 原论文对比了 Forward KL, Reverse KL 和 JSD, 全词表蒸馏的主实验跑下来效果最好的是 **Forward KL** 配合 KL clipping; 如果写成 sampled-token 形式, 则是逐 token 看 $\log \frac{\pi_\theta(y_t|x,c,y_{<t})}{\pi_\theta(y_t|x,y_{<t})}$ 的正负, 对应 Reverse KL.)

两边同一套权重, 唯一差别只在条件里有没有 $c$. 看了答案的自己赞同闭卷自己的这个 token 就抬, 不赞同就压. 相当于允许训练时偷偷看答案, 但不直接抄原话, 而是通过分布对齐把思路学过来. 上线时把答案 $c$ 抽掉, 只跑学生分支.

### 3.4 SDFT: 用专家示范防遗忘

[SDFT](https://arxiv.org/abs/2601.19897) (*Self-Distillation Enables Continual Learning*, Shenfeld et al., 2026) 盯着的是持续学习里的灾难性遗忘 (Catastrophic Forgetting). 新垂类任务来了, 直接拿外部语料跑 SFT, 很容易把模型原本的通用能力洗掉.

它同样是靠上下文学习 (ICL) 造一个自我教师: 学生分支不看示范, 只凭原始问题 $x$ 自己 on-policy 采样出回答 $y \sim \pi_\theta(\cdot|x)$; 教师分支把专家示范 $c$ 塞进 prompt 当上下文, **并不自己另写一条回答**, 而是沿着学生刚生成的这条 $y_{<t}$ 做前向打分, 给出 $\pi_{\bar\theta}(\cdot|x, c, y_{<t})$, 再在 $y$ 上最小化两边分布的 KL.

(别和 off-policy 蒸馏搞混: 如果让教师自己先写一条 $y_c$ 再让学生模仿, 那就又退回教师分布上的 BC 了, 而且师生各写各的也对不齐同一个 $y_{<t}$.) 这样不容易忘掉旧能力, 是因为全程都在学生自己生成的话上微调, 老师又本来就是“看了几个例子的自己”, 给出的分布离原本的权重不会太远, 不像直接灌外部 SFT 语料那样容易把旧分布扯坏.

论文里还有两个有点反直觉的细节. 一是理论推导明明按 Reverse KL 走的, 但官方代码里实际跑下来效果更好, 更稳的却是逐 token 的 Forward KL (同样算在学生自己的 rollout 上)——散度方向这事有时候真得跑了才知道. 二是教师权重不能直接抄当前正在更新的学生, 不然师生一起往歪处飘, 训着训着就炸; 完全冻死不动, 后期又跟不上学生进步. 最后用的还是老朋友 EMA (指数移动平均, $\bar\theta \leftarrow (1-\alpha)\bar\theta + \alpha\theta$), 让老师慢半拍跟着学生走.

### 3.5 SDPO: 把报错日志当成反馈

写代码和做难题时, 环境返回的其实不止一个 0/1, 还有编译器报错, 测试断言堆栈, 部分通过的用例. 这些富文本反馈明明说了代码**为什么**挂, GRPO 却全扔了, 只留一个标量.

[SDPO](https://arxiv.org/abs/2601.20802) (*Reinforcement Learning via Self-Distillation*, Hübotter et al., 2026) 把这些报错捡了回来:
对问题 $x$ 从当前策略采样 $G$ 个回答 $\{y_i\}_{i=1}^G$, 全扔进沙箱拿反馈 $\{f_i\}$ (组内有成功样本时, 成功样本本身也能塞进去当参考).

接着给每条回答拼一个事后复盘的教师上下文——包含问题 $x$, 刚才那次失败尝试以及对应的报错反馈 (整体记入条件 $f_i$, 相当于告诉教师“上次这样写挂在了这里, 现在请你重新评估”, 注意不是把标准答案直接照抄给它泄题), 然后沿同一条原始轨迹 $y_{i,<t}$ 做 KL 对齐:

$$
\mathcal L_{\mathrm{SDPO}}(\theta) = \sum_t D_{\mathrm{KL}}\left(\pi_\theta(\cdot|x,y_{i,<t}) \,\|\, \mathrm{sg}\left[\pi_{\bar\theta}(\cdot|x,f_i,y_{i,<t})\right]\right)
$$

写成 token 级优势就是:

$$
A_{i,t}^{\mathrm{SDPO}}(\hat y_t) = \mathrm{sg}\left[\log\frac{\pi_{\bar\theta}(\hat y_t|x,f_i,y_{i,<t})}{\pi_\theta(\hat y_t|x,y_{i,<t})}\right]
$$

其中 $\pi_{\bar\theta}$ 是正则化后的教师 (通常是学生权重的 EMA). RL 里最头疼的信用分配, 就这么折算成了“知不知道报错”的对数概率比: 教师看完报错堆栈后, 觉得该留的 token 优势为正, 觉得写出 bug 的那个位置优势直接为负. 对比 GRPO 里整条轨迹共享一个标量, 第 27 步的逻辑硬伤和第 296 步的普通换行终于不用背同一口锅了.

另外, 整个词表 $|V|$ 动辄十几万维, 全算一遍 KL 显存吃不消, SDPO 只挑学生概率最高的 Top-K 个候选来算 (再补一个尾部合并项, 一般 $K=20$ 或 $100$), 省掉不少算力和显存.

在 LiveCodeBench v6 上 (Qwen3-8B, Base 27.9%), SDPO 跑到了 48.8%, 比 GRPO 的 41.2% 高出一截, 而且只用约 1/4 的生成次数就追平了 GRPO 的最终分数; 回复平均长度也只有 GRPO 的约 1/3——信号指路清楚之后, 模型不需要靠啰嗦凑长度去试探奖励, 顺带压住了 length hacking. (不过它也挑基座: 太小的模型比如 0.6B 本身 ICL 纠错能力弱, 收益就有限.)

---

把这三套自蒸馏放在一起对比:

| 方法                                    | 教师多看的特权信息 $c$      | 教师怎么给信号                         | 信息何时出现 | 解决什么问题                |
| :-------------------------------------- | :---------------------------- | :------------------------------------- | :----------- | :-------------------------- |
| [OPSD](https://arxiv.org/abs/2601.18734) | 题目的参考答案 / 验证过的解法 | 沿学生闭卷轨迹逐 token 打分            | 作答前已知   | 没外部强教师时做推理蒸馏    |
| [SDFT](https://arxiv.org/abs/2601.19897) | 领域专家示范示例              | 同样沿学生 on-policy 轨迹逐 token 打分 | 作答前已知   | 持续学习 / 垂类微调防遗忘   |
| [SDPO](https://arxiv.org/abs/2601.20802) | 报错日志 / 组内成功样本       | 沿学生原始轨迹做“事后诸葛亮”重评     | 作答后回溯   | 富反馈下的 token 级信用分配 |

---

### 3.6 $\pi$-Distill: 非对称特权框架

把 OPSD, SDFT, SDPO 摆一块看, 它们长得几乎一模一样: 都不再要求师生是两个大小不同的模型, 而是同一个模型看两份不对称的输入, 视野更广的那一侧当老师, 视野受限的那一侧当学生.

这套思路在 [$\pi$-Distill](https://arxiv.org/abs/2602.04942) (*Privileged Information Distillation for Language Models*, Penaloza et al., 2026) 里被整理成了特权信息蒸馏的视角. 说严谨一点: 原论文里的 $\pi$-Distill 算法本身还做了同参师生联合 RL 优化 (同时用任务 reward 训带特权信息的教师, 并加一个朝向 $\mathrm{sg}(\text{student})$ 的 KL 约束防止教师跑偏); 如果只看上面这几个方法共享的单向自蒸馏骨架, 可以简化写成:

* 学生分支 (只看上线时能拿到的输入): $p_t(\cdot) = \pi_\theta(\cdot \mid x, y_{<t})$;
* 教师分支 (额外拿到特权信息 $c$): $q_t(\cdot) = \pi_{\bar\theta}(\cdot \mid x, c, y_{<t})$, 其中 $\bar\theta$ 是当前权重 $\theta$ 或其 EMA 版本.

优化目标统一为:

$$
\mathcal L_{\text{self-OPD}}(\theta) = \mathbb E_{(x, c)} \mathbb E_{y \sim \pi_\theta(\cdot \mid x)} \left[ \sum_{t=1}^T D\left( p_t(\cdot),\, \mathrm{sg}[q_t(\cdot)] \right) \right]
$$

这里的散度 $D$ 常用 Reverse KL, 不过像前面 OPSD 和 SDFT 那样, 具体任务里也会换成 Forward KL 或 JSD. 条件 $c$ 换成参考答案就是 OPSD, 换成专家示范就是 SDFT, 换成运行报错就是 SDPO; 如果换成系统提示词, 操作手册或历史经验, 就是 [OPCD](https://arxiv.org/abs/2602.12275) (*On-Policy Context Distillation*, Ye et al., 2026)——把又长又贵的 system prompt 直接蒸进权重里, 上线时省掉那一大坨上下文.

公式里的 $\mathrm{sg}$ 不能省. 如果两边同时传梯度, 优化器会偷懒: 与其逼学生变聪明去追老师, 不如让拿了答案的老师往学生那边糊弄, 两边分布一拍即合, 特权信息带来的优势就没了.

也不是随便往 prompt 里塞点东西都能蒸得动. 首先 $c$ 和问题 $x$ 之间得有能推出来的因果联系, 如果 $c$ 是个纯随机密码或外部私有状态, 学生测试时只看 $x$ 根本猜不到, 硬蒸出来的全是噪声. 其次步子不能扯太大, 看了答案的教师有时直接跳步写结论, 闭卷学生现在只能一步步推, 路径差太远时硬拉反而容易崩. 开训前最好固定一批学生的 rollout 前缀, 测一下教师加 $c$ 和不加 $c$ 的续写质量——要是塞了 $c$ 连老师自己都没变准 (甚至被错误 hint 带偏), 那这轮自蒸馏大概率是在倒车.

还有个坑: 自蒸馏因为总往“看过答案/示范”的模式收拢, 训久了输出会变单一, 甚至把模型原本的探索性 (比如“等一下, 让我再检查一遍”这类自我质疑的词) 压没了, pass@k 跟着往下掉. 所以后面大家会盯紧熵和多样性, 很少只靠纯自蒸馏一路狂训.

### 3.7 MOPD: 多教师融合

前面聊的基本都是一师一生. 做通用模型时, 要同时顾着竞赛数学, 写代码, 搜索推理和安全对齐, 很难一开始就训出一个全能单教师. 很自然的办法是先请几位偏科大佬, 再把他们揉进一个学生里——这就是 **MOPD (Multi-Teacher OPD)**.

不过有个小前提: 这几个教师最好从同一个底模分叉出去 (先同一套 SFT 得到基础 checkpoint, 再各自去垂直领域跑 RL). 这样 tokenizer 完全一致, 表示空间离得近, 不会因为分词对不齐或基础格式打架引入额外噪音.

最容易想到的融合方式是把 $K$ 个教师的分布直接加权平均:

$$
q_{\mathrm{mix}}(a|s) = \sum_{k=1}^K w_k \, q_k(a|s)
$$

然后让学生去拟合 $q_{\mathrm{mix}}$. 但真这么干很容易撞车: 数学老师偏好化简和符号推导, 代码老师偏好防御式判断和函数拆解, 同一个前缀上几个老师往不同方向拽, 梯度互相抵消, 学了代码忘了数学, 补了数学代码又掉 (这不是我吗?).

所以真跑 MOPD 时, 很少每步把所有教师平均起来, 大多是按 prompt 领域做路由:

* 比如小米的 [MiMo-V2-Flash](https://arxiv.org/abs/2601.02780) (2025.12 开源 / 2026.01 技术报告): 先独立训出多个领域专家教师 (代码, 搜索, 工具调用, 数学, 通用推理, 安全等), 到 MOPD 阶段, 学生在自己的分布上采样, 按当前 prompt $x$ 属于哪个领域路由到对应的专家教师 $\pi_{\mathrm{domain}(x)}$, 用 sampled-token 的 reverse-KL log-ratio 再拼上可验证的结果奖励 (ORM advantage) 一起更新. 这样既不用同时给所有教师算全词表 logits, 也避开了直接做 weight merge 常见的能力互相干扰;
* [DeepSeek-V4](https://huggingface.co/deepseek-ai/DeepSeek-V4-Pro) (2026.04) 也是这套路子: 先通过 SFT 和 RL 独立把各领域专家养强, 再用 OPD 统一整合回一个模型.

Prompt 级路由在领域边界清楚时又快又稳, 软肋是遇到跨界题 (比如“用 Python 写脚本数值验证一个数论猜想”), 单指派一个老师就不够用了. 所以也有人在试逐 token 动态门控, 让权重 $w_k(s_t)$ 跟着当前前缀变——前半段听数学老师推公式, 后半段听代码老师写实现. 听着很美, 但门控在训练初期很容易塌缩, 偷懒一直只选最强的那个老师, 得靠熵正则或最小使用率约束拉住, 再配合梯度冲突处理, 用起来远不如按 prompt 路由省心.

### 3.8 怎么把 Reward 接回来, 甚至超越教师?

看到这你可能会想起 1.3 和 2.6 埋的坑: 不管是外师 OPD, 自蒸馏还是 MOPD, 只要 loss 里只有模仿教师的 KL, 学生学得再好, 上限还是被老师摁着. 那怎么把“有带宽但有偏”的 Teacher 和“稀疏但目标对齐”的 Reward 真正捏到一起, 甚至让学生超过老师?

#### 3.8.1 直接接上可验证 Reward (Reward-Tilted / OPD + RL)

回头看 2.4 节那个最经典的 KL 约束 RL 目标: $J(\theta) = \mathbb E[R(\tau)] - \beta D_{\mathrm{KL}}(\pi_\theta \| \pi_{\mathrm{ref}})$. 把里面兜底的参考模型 $\pi_{\mathrm{ref}}$ 换成教师 $q$, 就得到:

$$
J_{\mathrm{OPD+RL}}(\theta) = \mathbb E_{y \sim \pi_\theta(\cdot|x)}[R(x,y)] - \beta D_{\mathrm{KL}}\left(\pi_\theta(\cdot|x) \,\|\, q(\cdot|x)\right)
$$

它的最优解是 $\pi^*(y|x) \propto q(y|x)\exp(R(x,y)/\beta)$: 在教师分布 $q$ 的基础上按真实回报 $R$ 重新加权, 教师也会写错的那些低分路径会被压下去.

实际训的时候没人去显式算这个新分布, 直接在更新项里混一下就行. 像前面提的 [MiMo-V2-Flash](https://arxiv.org/abs/2601.02780), 是把 sampled-token 的教师 log-ratio 和结果奖励优势 $A_{\mathrm{ORM}}$ 塞进同一个 on-policy 更新里. 而在自蒸馏和长程 Agent 任务里, 特权教师有时自己都会看走眼 (比如检索错了参考技能), 所以像 [Self-Distilled RLVR](https://arxiv.org/abs/2604.03128) 和 [SDAR](https://arxiv.org/abs/2605.15155) 会把分工拆得更细: 让环境验证的 outcome reward 决定更新方向 (对就是正, 错就是负), 教师 gap 只调轨迹内部每个 token 学多学少, 再加门控衰减不靠谱的负向信号, 免得噪声教师把本来答对的轨迹带歪.

#### 3.8.2 不加新 Reward, 靠“奖励外推”超越教师 (G-OPD / ExOPD)

[G-OPD](https://arxiv.org/abs/2602.12125) (*Learning beyond Teacher*, Yang et al., 2026) 做了个很简单的代数变形. 标准 Reverse-KL OPD 要最小化 $D_{\mathrm{KL}}(\pi_\theta \| q)$, 翻个号就是最大化 $\mathbb E_{y\sim\pi_\theta}[\log q(y|x) - \log \pi_\theta(y|x)]$. 随便找一个参考模型 $\pi_{\mathrm{ref}}$, 往里同时加减一个 $\log \pi_{\mathrm{ref}}(y|x)$:

$$
J_{\mathrm{OPD}}(\theta) = \mathbb E_{y \sim \pi_\theta(\cdot|x)}\left[\log\frac{q(y|x)}{\pi_{\mathrm{ref}}(y|x)}\right] - D_{\mathrm{KL}}\left(\pi_\theta(\cdot|x) \,\|\, \pi_{\mathrm{ref}}(\cdot|x)\right)
$$

也就是说, 标准 OPD 在数学上等价于一个逐 token 的 KL 约束 RL: 隐式奖励就是教师相对参考模型的对数概率差 $\sum_t \log\frac{q(y_t|x,y_{<t})}{\pi_{\mathrm{ref}}(y_t|x,y_{<t})}$ (和 2.5.1 节 DPO 的隐式奖励长一个样), 只不过奖励和 KL 的权重被死死锁成了 `1 : 1`.

加个旋钮 $\lambda$ 把它松开:

$$
J_{\mathrm{G\text{-}OPD}}(\theta) = \mathbb E_{y \sim \pi_\theta(\cdot|x)}\left[\lambda \log\frac{q(y|x)}{\pi_{\mathrm{ref}}(y|x)}\right] - D_{\mathrm{KL}}\left(\pi_\theta(\cdot|x) \,\|\, \pi_{\mathrm{ref}}(\cdot|x)\right)
$$

(注意一旦 $\lambda \neq 1$, $\pi_{\mathrm{ref}}$ 就不会消掉了, 选谁很重要——通常选教师做 RL 之前的基座模型, 这样 $\log(q/\pi_{\mathrm{ref}})$ 抓到的刚好是教师在 RL 里学出来的那部分增量.) 它的最优解是:

$$
\log \pi_\theta^*(y|x) = \lambda \log q(y|x) + (1-\lambda)\log \pi_{\mathrm{ref}}(y|x) - \log Z(x)
$$

看 $\lambda$ 的取值就行:

* $0 < \lambda < 1$: 插值, 学生停在基座和教师之间, 偏保守;
* $\lambda = 1$: 退回标准 OPD, 追平教师;
* $\lambda > 1$ (ExOPD): 奖励外推, 把教师相对基座多出来的那部分偏好继续放大, 沿着 `基座 → 教师` 的方向再往前迈一步 (跟扩散模型里的 CFG 很像).

论文在 `Qwen3-4B-Non-Thinking` 上测下来, 取 $\lambda = 1.25$ 时, 数学单教师 ExOPD 在 AIME'24 上到了 62.7% (教师本身 58.0%); 多教师融合后, 单个学生的数学 (47.7 vs. 46.0) 和代码 (62.0 vs. 61.2) 平均分都略超了各自对应的领域专家. 当然外推不是越大越好, 拉到 $\lambda = 1.5$ 就会掉点——和 RL 一样, 过度放大隐式奖励也会 hack.

#### 3.8.3 跨阶段螺旋迭代 (Co-Evolution)

还有个更朴素的办法: 这一轮 MOPD 整合出来的统一学生, 本身已经吸收了多个领域的长处, 下一轮直接拿它当新起点再去跑专项 RL, 炼出更强的下一代教师, 再蒸回学生. 单次蒸馏追平甚至微超, 几轮滚下来上限就打开了.

### 3.9 拿不到 Token 概率时的黑盒蒸馏

前面所有方法都有一个隐含前提: 至少得拿到教师在学生轨迹上的 token 概率 (路线 1 要全词表 logits, 路线 2 要 sampled token 的 log-prob).

但很多时候这个前提不成立:

* 教师是闭源商业 API, 只吐文本, 不开放 log-prob (更别说对学生自定义前缀重打分);
* 师生 tokenizer 不同, 词表大小和切词方式对不齐, 概率没法逐位对应 (有人在做跨 tokenizer 映射, 但目前还不算省心);
* 教师输出带图表, 可执行脚本这类多模态或结构化产物, 没法直接摊成一个固定离散分布.

分布对齐走不通, 只能退一步: 保住学生自己的 On-Policy 采样, 把黑盒教师的文本产出折算成回答级标量奖励, 再交回 RL (比如 GRPO) 去训. 白盒里教师是分布, 黑盒里教师降级成了裁判.

#### 3.9.1 GAD: 训练判别器当奖励

[GAD](https://arxiv.org/abs/2511.10643) (*Black-Box On-Policy Distillation of Large Language Models*, Ye et al., 2025) 的做法很干脆: 拿不到教师分布, 就单独训一个判别器 $D_\phi$ 来学教师的品味——输入题目 $x$ 和完整回答 $y$, 输出一个标量分.

训练两步交替进行:

1. 固定判别器: 学生对一批题目采样若干回答, 拿 $D_\phi$ 的打分当 Reward 跑 GRPO 更新学生;
2. 固定学生: 把学生回答 $y^S$ 和黑盒教师的参考回答 $y^T$ 配对, 按“教师分应该高于学生分”的目标更新判别器:

$$
\mathcal L_D(\phi) = -\log\sigma\left(D_\phi(x,y^T) - D_\phi(x,y^S)\right)
$$

有点像 GAN, 判别器和学生互相追着跑. 但只要有可学习的打分网络介入, 就躲不开 RM 过优化的老毛病: 判别器分数涨不代表真做对了, 学生很快会摸出盲区刷格式分. 所以最终验收还是得靠独立 verifier 或人工评测.

#### 3.9.2 Rubric OPD (ROPD): 显式规则打分

相比训一个看不透的判别器, [ROPD](https://arxiv.org/abs/2605.07396) (*Rethinking Black-Box On-Policy Distillation: A Rubric-based Analysis*, Fang et al., 2026) 走了显式规则路线.

它拆成两个角色:

* Rubricator: 对照同一道题的教师参考回答和学生当前的 on-policy rollout, 动态拆出一套人类可读的带权重评分细则 (Rubric), 比如核心推理步骤有没有齐 (40%), 边界条件有没有漏 (30%), 最终结果格式对不对 (30%);
* Verifier: 按这套细则对每条学生回答逐项盲评, $v_{i,k} \in \{0, 1\}$ 表示第 $k$ 项过没过, 加权求和当奖励:

$$
r_i = \frac{\sum_k w_k v_{i,k}}{\sum_k w_k}
$$

注意同一轮同一道题的一组回答必须共用同一套 Rubric, 否则每条回答按不同标准打分, GRPO 算出来的组内相对优势就没有共同尺度了.

好处是人看得懂模型到底扣在哪, 细则有偏也能随时改; 坏处是 rubric 漏掉的坑裁判永远抓不到, 而且每次打分都要额外调 LLM, 开销比算白盒 KL 贵不少.

---

## 4. 演进路线的总结

```text
                  [监督信号带宽 (Feedback Bandwidth)]
                                ▲
                                │
               经典 KD / SFT    │   OPD 系列 / SDPO
            (离线轨迹, 容易漂移) │   (OPD + Reward / G-OPD 补齐对齐与上限)
                                │
 离线 (Off-Policy) ─────────────┼─────────────────────────────► 在线 (On-Policy)
                                │
               离线 DPO        │   PPO / GRPO
            (静态偏好对拟合)    │   (在线探索, 标量稀疏反馈)
                                │
```

回看来时路, 每一代方法基本都是在拆前一代的一个隐含假设:

* BC / SFT 假设专家数据覆盖了部署时会遇到的所有状态. 起步极快, 但轨迹一长学生走出分布, 误差就滚成 $O(\epsilon T^2)$;
* DAgger 发现让学生在自己 rollout 的状态上问老师, 就能把二次误差压成线性 $O(\epsilon T)$. 但上限还是锁死在老师手里;
* RL 干脆把老师请出去, 靠环境 reward 自己摸索. REINFORCE, Actor-Critic, GAE, PPO, GRPO, 一路上都在解决信用分配: 末端信号太弱就加 Critic, Critic 难训就用组内相对分, 怕跑偏就拴 KL 约束. 可 0/1 反馈的带宽终究太低, 知道终点好不好, 说不清中间哪一步走岔了;
* 于是 Teacher 又被请了回来. 这次不是退回抄书式的 BC, 而是把 Teacher 的高带宽信号嫁接到学生的 On-Policy 轨迹上. OPSD / SDFT / SDPO / OPCD 靠特权信息让模型自己造老师, MOPD 把多个领域专家揉进一个学生, OPD + Reward 和 G-OPD 接回真实回报甚至外推突破老师上限, 黑盒蒸馏则在拿不到概率时把文本折算回判别器或显式规则.

从 BC 到 RL 再到 OPD, Teacher 和 Reward 从对立走到统一 (马克思诚不欺我), 你中有我, 我中有你 (天下事坏就坏在这里?).

把目光放到别的领域也一样: 两派人马能吵得不可开交, 说明各自都有对方盖不住的长处, 谁也说服不了谁, 最后往往会被更高一层的框架统一起来. Teacher 给路径层面的信息, 告诉你别人会怎么走; Reward 给目标层面的信息, 告诉你这样走到底对不对——一个给导航, 一个给目的地.

成熟的系统不会二选一. 用 Imitation 做 guidance, 拿高带宽信号把起步和中间步骤拉正; 用 RL 做 autonomy, 防止学生把老师的坏习惯照单全收. 这就是为什么哪怕 reward 已经能判对错了, 我们还是得把 Teacher 请回来.
