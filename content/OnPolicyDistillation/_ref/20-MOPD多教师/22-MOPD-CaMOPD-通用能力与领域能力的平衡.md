---
title: "【OPD方法】CaMOPD: 在MOPD中,怎么让\"恢复通用能力\"和\"守住领域能力\"别打架 - 知乎"
topic: MOPD 多教师蒸馏
source: https://zhuanlan.zhihu.com/p/2057780074854854877
author: Lei Tian
votes: 32
chars: 6882
---

​目录收起一、背景二、问题动机三、核心 idea技术内容一:损失函数与梯度(先把 Vanilla MOPD 讲清楚)技术内容二:两个失败模式的形式化技术内容三:CaMOPD 的两大组件技术内容四:算法流程(Algorithm 1 逐步拆解)四、实验结果或亮点五、一句话结论论文信息
标题:Counteraction-Aware Multi-Teacher On-Policy Distillation for General Capability Recovery with Domain Preservation
作者:Tianlei Chen*, Jiao Ou*†, Ziyuan Liu, Ruiming Tang†, … , Han Li(快手 Kuaishou Technology;*共同一作,†通讯)
arXiv:2605.27115(cs.AI)

## 一、背景先把你放进这个问题所在的上下文里。现在做垂类模型有一套很常见的套路:拿一个开源通用模型(比如 Qwen3),用领域数据 SFT / RL 一通,变成一个"医疗模型"或者"角色扮演模型"。这一步叫领域专精(domain specialization)。

但专精有个人尽皆知的副作用:你越是把模型往某个垂类上掰,它原本的通用能力(数学、代码、指令遵循、写作)就掉得越厉害。这在持续学习里就是老问题——灾难性遗忘(catastrophic forgetting)。 传统的救法是"混数据 / 回放(replay)":训练时掺一批通用数据,或者定期把旧任务的样本翻出来再练一遍。但这类方法有个硬伤:它高度依赖大量高质量的原始数据,而这些数据你往往拿不到。 于是最近冒出来一条新路线:多教师 On-Policy 蒸馏(Multi-Teacher On-Policy Distillation,MOPD)。它的思路是,让 student 自己生成 rollout,然后用多个教师在这些自己生成的轨迹上打 token 级的反馈,把多个能力"蒸"回一个统一模型里。MiMo-V2-Flash[MiMo-V2-Flash technical report]、Nemotron-Cascade 2[Nemotron-Cascade 2]、GLM-5[GLM-5] 这些近期的 post-training pipeline 都用了这套思路。

这篇 CaMOPD 不是又发明一个新范式,而是盯着 MOPD 在一个现实约束下的两个具体崩坏点开刀。这个现实约束就是下面要讲的"覆盖不全(incomplete coverage)"。

## 二、问题动机特别注意：现有的 MOPD 有一个藏在纸面下的强假设：teacher-aligned prompt coverage(教师对齐的 prompt 覆盖)。翻译一下就是，你在做 MOPD 时喂进去的 prompt,得和教师当初训练时的数据分布对得上。

这个假设在什么时候成立?当你自己就是那个训练教师的人、手里有教师的原始训练数据的时候。但论文关注的场景恰恰相反，比如说： 你的通用教师 $T_g$ 是一个开源模型(比如原版 Qwen3-4B-Instruct),它的 post-training 数据你根本不知道、拿不到。
你手里只有领域 prompt(来自你自己的专精流程)和一批公开的通用 prompt(proxy prompts,代理 prompt)——比如 Nemotron 这种公开 SFT 语料。

这批 proxy prompt 和开源教师真实训练分布之间，覆盖是不完整的。作者不去试图重建那个看不见的隐藏分布(那太贵、甚至不可能)，而是直接问:在这种覆盖不全的设定下,原始MOPD 会出什么问题? 作者给出两个失败模式(failure modes)： Recovery-Preservation Counteraction(恢复-保持相互抵消):恢复通用能力的梯度,和保持领域行为的梯度,方向不一致,一旦在同一次更新里被平均到一起,就会互相抵消。
Weak-Signal Flattening(弱信号被抹平):在同一个教师分支内部,一批 prompt 的梯度又小又方向分散,它们在 full-batch 平均里占了权重,把那些真正有用的大范数梯度给"摊平"稀释了。

![](../images/6e338a05daf2966c1825f8e61440wjpg.jpg)

所以总结一下动机就是:当你没法保证 prompt 覆盖教师分布时,"通用恢复"和"领域保持"这两股力会在梯度层面打架,而且分支内部的弱样本还会拖累强样本。

## 三、核心 idea打个生活化的比方。想象你是个运动员,原来是全能选手(通用能力),后来专门苦练了举重(领域专精),结果发现自己跑步、游泳全退化了(遗忘)。现在你要一边找回跑步游泳(recovery),一边别丢举重(preservation)。

原味 MOPD 的做法,相当于每天上午练跑步、下午练举重、然后把两套训练效果直接叠加。问题是跑步和举重对肌肉的要求经常是冲突的(梯度方向相反),硬叠在一起,两边都练不到位。而且你的跑步训练菜单里混了一堆没营养的项目,把真正有效的高强度训练也稀释了。 CaMOPD 的两招正对着这两个毛病: 解耦交替训练(Decoupled Alternating Training):别再"上午+下午叠加"了,改成分开、错开做。默认连做 3 步"通用恢复",再插 1 步"领域复习"。两股梯度在不同的参数点上算,就不会在同一次更新里直接对冲。

这里说的 "一步 (training step)"= 一次完整的 "采一个 batch → 学生生成 → 算 loss → 更新一次参数" 的循环。再具体一点：
第 0、1、2 步 (连续 3 个 batch): 激活分支 = G (通用恢复)；
第 3 步 (第 4 个 batch): 激活分支 = D (领域保持)；
然后重复 G、G、G、D…… 如此循环
2. 基于 gap 的样本选择(Gap-based Sample Selection):训练菜单里,只挑那些"教师和学生差距最大"的样本来练——差距大 = 学生最需要被纠正 = 信号最有价值。把算力集中在这些高需求样本上,避免被低需求样本摊平。

CaMOPD 的精髓是两个"集中": 在时间维度上：把恢复和保持的更新分开,让每一股信号都有专门的更新步(集中方向);
在样本维度上：把更新集中到高纠正需求的样本上(集中强度)。而且它完整保留了 MOPD 的重要性采样内核,只是在外面加了调度和门控。

![](../images/f7d4b4030383dd3580561d4d1440wjpg.jpg)

### 技术内容一:损失函数与梯度(先把 Vanilla MOPD 讲清楚)要理解 CaMOPD 改了什么,得先把它的底座Vanilla MOPD 的 loss摆出来。

优势函数:teacher-student 的对数概率差MOPD 的核心信号是教师和学生在每个 token 上的 log 概率之差。论文把它定义成一个优势函数(公式 1): $\hat{A}{b,t}(\theta) = \text{sg}\!\left[\log \frac{\pi{T_b}(y_t \mid h_t)}{\pi_\theta(y_t \mid h_t)}\right]$ 翻译一下: $b \in \{g, d\}$ 是分支标记, g = 通用恢复(general), d = 领域保持(domain)。
$\pi_{T_b}$ 是对应分支的教师(通用教师 $T_g$ 或领域教师 $T_d$ ), $\pi_\theta$ 是学生。
$h_t = (x, y_{<t})$ 是到第 t 步为止的上文(prompt + 已生成的 token)。
$\text{sg}[\cdot]$ 是 stop-gradient(停梯度),意思是这个优势值只当"权重"用,不往回传梯度。
直觉:教师觉得这个 token 该给高概率、而学生给得低,这个差就大 → 说明学生在这里犯错了、最该被纠正。这个"差"就是学生要往教师靠拢的方向和力度。

分支级的 Vanilla MOPD loss 有了优势函数,单个分支的 loss 是(公式 2): $\mathcal{L}^{b}{\text{MOPD}}(\theta) = -\mathbb{E}{x\sim D_b,\, y\sim\pi_\theta(\cdot\mid x)}\left[\frac{1}{T}\sum_{t=1}^{T} w_t(\theta)\,\hat{A}{b,t}(\theta)\,\log\pi\theta(y_t\mid h_t)\right]$

逐项拆: $y\sim\pi_\theta(\cdot\mid x)$ :轨迹是学生自己生成的(这就是 "on-policy" 的含义)。
$w_t(\theta)$ :训练-推理重要性采样参数(training-inference importance sampling),用来修正采样分布和当前策略之间的偏差。(原文只说它是 importance sampling 参数,未给出具体展开形式,此处不臆测其闭式)
$\hat{A}{b,t}(\theta)\,\log\pi\theta(y_t\mid h_t)$ :这是标准的 policy-gradient 形态——用优势值加权 log 似然,优势为正就抬高这个 token 的概率。

### 技术内容二:两个失败模式的形式化CaMOPD 的两招是靶向治疗,所以得先看清病灶长什么样。

失败模式 1:Recovery-Preservation Counteraction(跨分支) Vanilla MOPD 在每一次参数更新里,都无条件把两个分支的梯度加起来(公式 3): $g_{\text{mix}}(\theta) = g_g(\theta) + g_d(\theta),\qquad g_b(\theta) = \nabla_\theta\mathcal{L}^{b}_{\text{MOPD}}(\theta)$ 作者观察到的现象是:通用恢复梯度 $g_g$ 和领域保持梯度 $g_d$ 在训练中持续处于冲突方向,证据是训练过程里跨域梯度点积持续为负(Figure 1 底部的曲线)。结果就是——一部分恢复方向,在同一次混合更新里被保持方向隐式抵消掉了。

这里的经验证据(梯度点积持续为负)是这篇论文最有说服力的一块:它不是嘴上说"会冲突",而是真的去测了两股梯度的内积,发现它长期是负的。这把"counteraction"从一个 hand-wavy 的说法变成了一个可观测的量。
失败模式 2:Weak-Signal Flattening(分支内) 这个问题发生在单个分支内部。Full-batch 平均会把所有采样样本一视同仁地聚合(公式 4): $g_g = \frac{1}{|B_g|}\left(\sum_{x_i\in S_g} g_g(x_i) + \sum_{x_j\notin S_g} g_g(x_j)\right)$

其中 $S_g$ 是那批纠正需求强的样本子集。问题是: 低需求的长尾( $x_j\notin S_g$ )靠占 batch 权重,稀释了高需求样本的贡献。
更麻烦的是,这些弱有效信号的样本,彼此之间的梯度方向还很分散(cross-sample gradient coherence 差),它们分散的方向进一步把那些大范数、最有用的梯度给摊平了。

### 技术内容三:CaMOPD 的两大组件组件 1:解耦交替训练(治 counteraction)

灵感来自持续学习里用 replay 缓解跨任务梯度干扰的做法。CaMOPD 用一个周期性调度把两股信号解耦(公式 5): $\mathcal{S} = \underbrace{G, \ldots, G}_{n_g},\, D$ 意思是:连做 $n_g$ 步通用恢复(G),再插 1 步领域保持(D),如此循环。默认 $n_g = 3$,即 3-1 调度。 关键机制:每一步只更新当前激活的那个分支 $b = \mathcal{S}(t)$ 。这样一来,通用梯度和领域梯度是在不同的参数点上分别计算的,不再被塞进同一次混合更新里对冲。

关键：为什么"错开算"就能减少对冲?因为对冲的本质是"两个反方向向量在同一点求和相互抵消"。你把它们拆到不同的更新步、不同的参数点上,每一步就只沿一个明确方向走,不存在当场抵消的问题。代价是恢复和保持之间有一点"时间差",但 3：1 这个比例(见超参分析)被验证是较好的折中。 组件 2:角色特定的 gap-based 样本选择(治 flattening) 先定义一个 label-free(不需要标注)的指标——rollout 生成时刻的初始 token 级 gap:

$\Delta_{b,i,t} = \log\pi_{T_b}(y_{i,t}\mid h_{i,t}) - \log\pi_\theta(y_{i,t}\mid h_{i,t})$ 然后两个分支用不对称的打分方式,这是这个组件最巧的地方: 通用恢复分支——用 token 平均的绝对 gap(公式 6): $s_g(x_i) = \frac{1}{T_i}\sum_{t=1}^{T_i}\lvert\Delta_{g,i,t}\rvert$

领域保持分支——用 token 平均的正 gap(公式 7): $s_d(x_i) = \frac{1}{T_i}\sum_{t=1}^{T_i}[\Delta_{d,i,t}]_+$ ( $[\cdot]_+$ 表示取正部) 为什么要不对称?作者的解释很清楚: 通用恢复:任何大的师生偏差(不管正负)都是有用的恢复信号,所以用绝对值,双向都抓。
领域保持:只关心那些领域教师给的概率比当前学生高的 token(正 gap),避免去过度惩罚学生已经做得不错的领域行为。用正部就是只在"该补"的地方补,不在"已经会"的地方乱动。

有了分数,再做基于累积 gap-score mass 的前缀选择(公式 8): $k_b = \min\left\{k : \frac{\sum_{j=1}^{k} s_b(x_{(j)})}{\sum_{j=1}^{\lvert B_b\rvert} s_b(x_{(j)})} \geq \rho_b\right\}$ 这个的含义是:把样本按分数降序排,选出最小的前缀 $k_b$ ,使得这个前缀覆盖了目标比例 $\rho_b$ 的总 gap-score(默认 0.8,两个分支都用)。选中的子集 $S_b = \{x_{(1)}, \ldots, x_{(k_b)}\}$ ,loss 只在这个子集上算。

最后,为了在这些高优先样本上加大优化力度,引入分支特定的缩放比 $r_b$ (默认 $r_g = 2, r_d = 1$),给选中样本的教师反馈乘个系数。最终 CaMOPD 目标(公式 9): $\mathcal{L}^{\text{CaMOPD}}{b}(\theta) = -\frac{1}{\lvert S_b\rvert}\sum{x_i\in S_b}\frac{1}{T_i}\sum_{t=1}^{T_i} w_t(\theta)\cdot\left[r_b\,\hat{A}{b,t}(\theta)\right]\log\pi\theta(y_{i,t}\mid h_{i,t})$

对比公式 2（原始版本）,变化就三处: 期望的样本范围从全 batch 变成了选中子集 $S_b$ ;
优势值前面多了个缩放 $r_b$ ;
重要性采样内核 $w_t(\theta)$ 原封不动保留。 这个 $\rho + r_b$ 的组合很有意思: $\rho = 0.8$ 意味着并不是只留最尖的那几个样本(那样覆盖太窄),而是留下能覆盖 80% gap-score 质量的一批(较宽的覆盖);再靠 $r_g = 2$ 把这批样本的梯度整体放大。是"较宽覆盖 + 放大信号"的组合拳,而不是"极端稀疏筛选"。这一点在超参分析里被明确验证为最优。

### 技术内容四:算法流程(Algorithm 1 逐步拆解)把上面的东西串成一个训练循环。对每个训练步 $t = 0, \ldots, T-1$:

定分支: $b \leftarrow \mathcal{S}(t)$ : 按 3-1 调度决定这一步是通用恢复(g)还是领域保持(d)。
定缩放: $r_b \leftarrow r_g$ (若 $b=g$ )，否则 $r_b \leftarrow 1$ 。
采 prompt:从对应数据流 $D_b$ 里采一个 batch $B_b$ 。
on-policy 生成:学生 $\pi_\theta$ 对每个 $x_i$ 生成响应 $y_i$ (轨迹是学生自己跑的)。
算初始 gap: $\Delta_{b,i,\tau} = \log\pi_{T_b}(y_{i,\tau}\mid h_{i,\tau}) - \log\pi_\theta(y_{i,\tau}\mid h_{i,\tau})$ 。
打分: 
$b=g$ 用绝对 gap；
$b=d$ 用正 gap；

选子集:按累积 gap-score mass 选最小前缀 $k_b$ ,得到 $S_b$ 。
算 loss:在 S_b 上用公式 9 算 $\mathcal{L}^{\text{CaMOPD}}_b(\theta_t)$ 。
更新: $\theta_{t+1} \leftarrow \theta_t - \eta\nabla_\theta\mathcal{L}^{\text{CaMOPD}}_b(\theta_t)$ 。

## 四、实验结果或亮点挑 4 个最核心的结论:

结论 1:通用能力恢复上,CaMOPD 全面领先。 角色扮演场景下,LiveCodeBench v5 从 31.54 抬到 37.28,Arena-Hard v2 创意写作从 13.7 抬到 33.3,LiveBench 1125 从 58.90 抬到 63.50;医疗场景下,9 个通用 benchmark 里赢了 7 个,LCB v5(51.25→56.63)、IF-Eval(48.06→59.89)、LiveBench(42.80→49.00)提升尤其大。

这说明:在覆盖不全的现实设定下,把恢复信号解耦 + 集中,确实能把通用能力找回来更多；
结论 2:领域能力没有被牺牲。 两个场景里,CaMOPD 和各 baseline 在领域指标上都保持在"接近或超过对应领域教师"的水平。作者的解读是——MOPD 训练机制本身就足以保护已获得的领域能力,CaMOPD 的增益主要花在通用恢复上,而没有以掉领域为代价。角色扮演领域平均分:CaMOPD 45.00 vs Vanilla MOPD 42.86 vs Relaxed OPD 43.28 vs SelecTKD 41.79——领域分反而是它最高。

结论 3:梯度一致性分析,验证了"治 flattening"的机制确实生效。 作者定义了梯度一致性 $\text{Coh}(A) = \frac{\lVert\sum_{i\in A} g_i\rVert}{\sum_{i\in A}\lVert g_i\rVert}$ ,以及选中子集相对全 batch 的一致性增益 $\text{GCG} = \frac{\text{Coh}(A_{\text{selected}}) - \text{Coh}(A_{\text{full}})}{\text{Coh}(A_{\text{full}})}\times 100\%$ 。结果两个域的 GCG 都为正(角色扮演的领域分支增益尤其大)。这直接支撑了"gap-based 选样能减少弱信号抹平、产生更一致的更新方向"这个 motivation。

结论 4:消融清楚地拆出了两招各自的贡献。(Table 3,角色扮演) w/o dec (1:1)(不解耦、1:1 混):RP Avg 42.86
w/o dec (3:1)(不解耦、把恢复数据比例提到 3:1):RP Avg 41.99——光加恢复数据比例,通用是涨了几项,但领域反而掉了,说明混合更新的 counteraction 还在。
w/o sel(用解耦交替,但关掉 gap 选样):RP Avg 42.60——解耦本身就能带来提升。
CaMOPD(全量):RP Avg 45.00——加上 gap 选样后拿到最好的整体折中。

这说明两招是互补的:解耦治跨分支对冲,选样治分支内稀释,缺一效果都打折。

## 五、一句话结论CaMOPD 指出多教师 On-Policy 蒸馏在"通用教师是开源黑盒、prompt 覆盖不全"这个现实场景下会有两个梯度层面的病(跨分支的恢复-保持对冲、分支内的弱信号抹平),用"解耦交替训练 + 角色特定的 gap-based 样本选择"两招对症下药,在角色扮演和医疗推理两个垂类上把通用能力恢复得比 baseline 更好,同时守住领域能力,并用梯度点积和一致性增益给出了机制层面的经验证据。

送礼物还没有人送礼物，鼓励一下作者吧所属专栏 · 2026-07-30 11:53 更新

![](../images/bde56e5e8e0720wjpgsource172ae18b.jpg)

OPD 在线蒸馏

![](../images/b6d9b2755d495eljpgsource172ae18b.jpg)

Lei Tian​

![](../images/8768ab807e017elpngsource32738c0c.jpg)

知势榜科技互联网领域成长力榜上榜答主28 篇内容 · 1273 赞同取消订阅最热内容 ·【Part-1】【OPD综述】三万字长文精讲 2026 上半年的 On-Policy Distillation编辑于 2026-07-07 11:42・北京大语言模型[话题]强化学习 (Reinforcement Learning)大模型后训练​赞同 32​​添加评论​51 ​7 ​分享​申请转载​​