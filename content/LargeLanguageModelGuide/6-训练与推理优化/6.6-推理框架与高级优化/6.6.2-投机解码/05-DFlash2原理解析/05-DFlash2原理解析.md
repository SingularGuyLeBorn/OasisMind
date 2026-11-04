---
title: "05 · DFlash2:局部卷积与候选路径选择"
category: "推理加速"
published: true
excerpt: "逐项解释 DFlash2 如何利用候选选择空间,缓解块尾衰减,并分析实现,分布保持,消融结果和运行时约束."
tags: ["DFlash2", "DFlash", "Dynamic Convolution", "Candidate Selector", "Speculative Decoding"]
---
# · DFlash2: 局部卷积与候选路径选择

如[上文结尾](../04-DFlash原理解析/04-DFlash原理解析.md#9-一次并行前向留下的两个误差来源)所述, DFlash 用一次块前向消除了草稿主干的逐 token 计算链, 但仍留下两类相互独立的问题: 块尾表示退化会让正确 token 掉出候选集; 逐位置独立 top-1 又可能错过已经在候选集中的正确 token. 用上文的记号表示, 前者限制候选召回 $r_t(K)$, 后者限制候选选择 $s_t(K)$.

DFlash2 没有放弃 DFlash 的并行主干, 而是在这两处分别补上条件信息. 候选生成之前, 局部双抽头动态深度卷积改变草稿隐藏状态 $h_t$ 与 unary logits $U_t$, 缓解块尾分布退化; 候选生成之后, 前驱条件选择器在各位置的 top-$K$ 之间寻找连贯路径, 使当前位置能够利用已经选出的前驱 token. 两个模块分别对应 DFlash 结尾提出的候选生成问题与路径选择问题.

目标特征注入, 掩码块主干和一次全词表 LM head 均沿用 DFlash. 卷积对整个掩码块并行执行; selector 的相邻候选打分也可并行, 只有沿预计算分数选出路径的短 walk 依赖前驱 token. 因此, DFlash2 增加了局部条件依赖, 却没有重新引入逐 token 的草稿 Transformer 或全词表 LM head 前向.

## 两个误差阶段对应两个模块

| DFlash 中的误差 | DFlash2 改动 | 作用阶段 | 直接作用 |
|---|---|---|---|
| $y_t^*\in\mathcal C_t$, 独立 top-1 却没有选中它 | 前驱条件候选选择器 | 候选生成之后 | 用前一个已选 token 提高 $s_t(K)$ |
| 块尾位置的候选分布逐步退化 | 局部双抽头动态深度卷积 | 候选生成之前 | 在草稿层内传递相邻位置隐藏信息 |

沿用 [DFlash 第 1 节](../04-DFlash原理解析/04-DFlash原理解析.md#1-dflash-要消除哪段串行路径)的"我爱"示例: 当"因"已经位于 x6 的 top-$K$, selector 可以利用前驱条件把它选入路径; 若块尾的正确 token 已经不在 top-$K$, selector 便无从恢复. 局部卷积作用在候选生成之前, 官方消融验证了它对块尾条件 Recall@1 的改善, 但没有单独报告卷积后的 Recall@16.

![DFlash 独立 Top-1 与 DFlash2 相邻候选选择](../images/fig-dflash-vs-dflash2-token-path.png)

### 选择器为何从 top-16 出发

官方技术说明对五层 Qwen3-4B DFlash 做条件 recall 分析:

| 指标 | 位置 0 | 位置 1 | 位置 2 | 位置 3 | 位置 4 | 位置 5 | 位置 6 | 平均接受长度 |
|---|---: |---: |---: |---: |---: |---: |---: |---: |
| Recall@1 | 85.4% | 80.3% | 79.4% | 78.3% | 77.5% | 75.9% | 72.9% | 4.27 |
| Recall@16 | 99.5% | 97.3% | 94.8% | 92.6% | 90.8% | 89.4% | 87.8% | 6.79(oracle) |

实验条件为 GSM8K, 前序草稿位置均正确; 接受长度包含 verifier 的下一个 token. top-1 与 top-16 的差距说明, 大量错误来自候选排序而非候选召回. DFlash2 因而保留 DFlash 的全词表 unary 计算, 只在 top-16 内增加低成本路径选择.

## 前驱条件候选选择器

设 DFlash 在位置 $t$ 的 unary logit 为 $U_t(b)$, 候选集为

$$
\mathcal C_t=\operatorname{TopK}(U_t, K).
\tag{1}
$$

对前驱 token $a$ 与当前候选 $b\in\mathcal C_t$, DFlash2 定义

$$
S_t(a, b)=U_t(b)
+\left\langle A(a)\odot H(h_t), B(b)\right\rangle.
\tag{2}
$$

$A$,$B$ 是前驱与后继 token 的低秩 codebook;$H$ 把当前位置隐藏状态投影到相同秩空间, 并作为上下文门控制各维匹配强度. 公开默认配置为 rank 256,$K=16$. 第二项可看作由当前上下文调制的低秩相邻 token 双线性打分.

算法上可以预计算相邻位置的 $K\times K$ 候选格, 再从已验证锚点 $a_0$ 出发做短路径遍历. vLLM 将选择过程拆成 top-$K$, lattice 和 walk; 固定的 Transformers 参考实现采用逐位置循环, 每一步只计算"实际已选前驱到当前 $K$ 个候选"的一行分数. 两种实现都只运行一次草稿 Transformer 和一次全词表 LM head, 差别在 selector 是物化完整候选格, 还是按已选前驱逐行计算.

当 $T>0$, 且候选分布只做温度 softmax 时,

$$
q_t(b\mid a_{t-1}, h_t)=
\frac{\exp(S_t(a_{t-1}, b)/T)}
{\sum_{c\in\mathcal C_t}\exp(S_t(a_{t-1}, c)/T)},
\quad b\in\mathcal C_t,
\tag{3}
$$

候选集外取零. Z Lab 固定修订中的 Transformers 实现只对 selector top-16 scores 应用温度; 请求的 top-p, top-k 用于目标分布 $p$, 随后按候选 token ID 把稀疏 $q$ 散射到完整词表残差. 其他运行时如果改变 selector 分布变换, 接受—校正阶段需要使用改变后的实际 $q$.

当 $T=0$ 时, selector 直接对 $S_t$ 取 argmax, 目标端执行确定性的连续匹配; 式(3)的 softmax 和随机拒绝采样不参与这一分支.

### 选择器消融

五层 Qwen3-4B, GSM8K 的独立选择器消融如下, 时延为相对纯 DFlash 的 draft–verify 周期开销:

| 方法 | 新增参数 | 新增周期时延 | $T=0$ 接受长度 | $T=1$ 接受长度 |
|---|---: |---: |---: |---: |
| DFlash | — | — | 4.27 | 3.78 |
| DSpark correction | 77.8M | 9.6% | 4.49 | 4.08 |
| DFlash2 path selector | 2.0M | 0.6% | 4.61 | 4.25 |

该实验隔离了 path selector, 没有加入卷积. 它表明在此设置中, 候选重排带来 0.34–0.47 个 token 的接受长度增益, 同时避免顺序全词表校正的参数与时延成本.

**局部动态卷积**

选择器只能从已有候选中挑选. 当 DFlash 的 Recall@16 从首位置 99.5% 降到末位置 87.8% 时, 块尾还存在候选集质量下降. 官方分析将其称为 suffix decay.

简单加深草稿网络可以改善末端: 五层 DFlash 的末位置 Recall@1 为 72.86%, 十五层为 78.73%. 十五层同时把草稿参数扩大到约三倍, 并增加 15.2% 周期时延. DFlash2 使用专门处理短程依赖的局部双抽头动态深度卷积:

$$
\operatorname{Conv}_k(x)_t
=k_{t, 0}\odot x_t+k_{t, 1}\odot x_{t-1}.
\tag{4}
$$

写出通道 $c$ 及其分组 $g(c)$:

$$
\operatorname{out}_{t, c}
=\sum_{o=0}^{1}
\left(k^{\mathrm{base}}_{o, c}+\delta_{t, o, g(c)}\right)x_{t-o, c}.
\tag{5}
$$

每个系数包含可学习基础核和由当前隐藏状态生成的动态修正; 公开配置让每 16 个通道共享一组修正. 输入投影同时生成子层前, 子层后所需的动态核. 卷积放在每个草稿层的 attention 子层前后, MLP 子层前后.

第一个待预测位置的左邻表示来自本块锚点, 即最终一个已验证 token; 后续位置读取块内相邻隐藏表示. 在每次子层前或子层后的卷积调用中, 该阶段所有槽位的 $x_t$ 已同时产生, 因此卷积可以并行处理整块; 它不等待前一个 token 被采样.

### 为什么使用局部算子

DFlash 的 attention 同时承担读取长前缀与建立块内依赖两项工作. 官方统计显示, 块内注意力权重占比从第一层平均约 30% 降到第五层约 8%, 后层的块内权重还集中在少数注意力头. 加入卷积后, 第四至第五层的平均块内注意力权重占比从 9.4% 降到 0.5%, 与卷积承担局部传播, attention 继续读取上下文的分工一致.

五层 DFlash 加卷积后, 末位置 Recall@1 提高到 77.61%, 接近十五层的 78.73%; 新增参数为 16.5M(约 3%), 周期时延增加 0.7%. 这些结果表明, 在 Qwen3-4B, GSM8K 的受控实验中, 局部卷积比直接加深主干更有效率.

### 两个模块如何组成一次推理周期

1. DFlash 主干用锚点, mask 和目标特征 KV 注入, 一次产生所有位置的隐藏状态与 unary logits;
2. 每层内部的局部动态卷积加强相邻隐藏状态传播;
3. 每个位置保留 unary top-$K$ 候选;
4. selector 计算相邻候选对的条件分数: 可物化候选格, 也可按已选前驱逐行计算;
5. 从锚点开始沿条件分数选择短路径, 形成候选块;
6. 目标模型一次验证候选, 并按实际 selector 分布执行接受—校正;
7. 缓存推进到实际提交的前缀.

DFlash2 的"一次前向"指一次草稿 Transformer 主干前向. top-$K$, lattice 打分, 路径 walk, 目标验证和缓存操作仍有独立成本.

## 分布保持如何证明

DFlash2 的 selector 使位置 $t$ 的提议分布依赖已经选出的 $a_{t-1}$. 在每个实际可达前缀上, 令目标分布为 $p_t$, selector 后的实际提议分布为 $q_t$. 候选 $Y_t\sim q_t$ 的接受概率为

$$
\alpha_t(Y_t)=\min\! \left(1, \frac{p_t(Y_t)}{q_t(Y_t)}\right).
\tag{6}
$$

首次拒绝时使用

$$
r_t(v)=
\frac{[p_t(v)-q_t(v)]_+}
{\sum_z[p_t(z)-q_t(z)]_+}.
\tag{7}
$$

对任意 token $v$, 接受候选贡献

$$
q_t(v)\min\! \left(1, \frac{p_t(v)}{q_t(v)}\right)
=\min(p_t(v), q_t(v)),
$$

拒绝概率为

$$
1-\sum_z\min(p_t(z), q_t(z))
=\sum_z[p_t(z)-q_t(z)]_+.
$$

把拒绝概率乘以式(7), 得到 $[p_t(v)-q_t(v)]_+$; 与接受贡献相加恰为 $p_t(v)$. 该单步结论在每个已接受条件前缀上重复应用, 因此最终序列分布与目标模型一致.

top-$K$ 截断不会破坏推导: 候选集外令 $q_t(v)=0$, 这些 token 仍保留在 $p_t$ 与拒绝后的正残差中. 验证器必须使用 selector, 温度和其他采样变换之后的实际 $q_t$; 直接用 DFlash unary softmax 代替式(3)会漏掉前驱条件修正.

完整的 EOS, bonus, 长度边界与缓存回滚推导见 [6.6.2.5](../07-投机采样数学证明与参考实现/07-投机采样数学证明与参考实现.md).

### 训练目标与公开配方

官方技术说明与发布推理代码没有公开 DFlash2 检查点的完整损失组合, 数据配方和参数自由度. vLLM Speculators 提供一套实验性训练设计:

$$
\mathcal L_{\mathrm{Speculators-DFlash2}}
=\mathcal L_{\mathrm{unary}}
+\lambda_{\mathrm{sel}}\mathcal L_{\mathrm{selector}}.
\tag{8}
$$

$\mathcal L_{\mathrm{unary}}$ 可使用 KL 等 DFlash 家族损失;$\mathcal L_{\mathrm{selector}}$ 在 top-$K$ 候选上做 hard cross-entropy, 并以真实前一 token teacher forcing. 目标 token 未进入 unary top-$K$ 时, 训练和验证 loss 用它替换最弱候选, 使 $K$ 类交叉熵有定义; 实际服务不做这项替换. 两项损失可使用固定指数衰减或 D-PACE 位置权重.

这套方案是一条公开可实现的训练路径. Speculators 与发布检查点应视为不同训练配方; Speculators 的全词表 codebook 与发布说明中的参数化口径不同, 两者的参数量也不宜直接比较.

## 组合后的实验结果

### Qwen3.5-4B 匹配训练设置

Inco AI 对自行训练的 DFlash 与 DSpark 使用匹配设置; MTP 使用模型原生模块. thinking enabled, temperature 1.0, top-p 0.95, top-k 20, presence penalty 1.5, 接受长度包含 verifier token:

| 数据集 | MTP | DFlash | DSpark | DFlash2 |
|---|---: |---: |---: |---: |
| GSM8K | 4.78 | 4.99 | 5.69 | **6.20** |
| MATH-500 | 5.04 | 5.42 | 6.20 | **6.76** |
| HumanEval | 4.84 | 5.43 | 5.80 | **6.28** |
| MBPP | 4.16 | 4.49 | 4.96 | **5.41** |
| MT-Bench | 3.90 | 4.26 | 4.77 | **5.20** |
| 平均 | 4.54 | 4.92 | 5.49 | **5.97** |

DFlash2 相对 DFlash 的平均接受长度增加 1.05(约 21%); selector 与卷积合计增加约 1.3% draft–verify 周期时延. 该表展示接受长度, 不直接等同于端到端吞吐增幅.

### 发布检查点

| 目标模型与块长 | 对照 | 对照均值 | DFlash2 均值 |
|---|---|---: |---: |
| Qwen3.8-27B, block size 8 | 原生 MTP | 4.28 | **4.80** |
| Qwen3.8-27B, block size 8 | 社区 DSpark | 3.62 | **4.80** |
| Muse Glimmer, block size 16 | 官方 DFlash | 4.44 | **5.70** |
| Muse Glimmer, block size 16 | 社区 DSpark | 4.48 | **5.70** |

不同表中的模型, 检查点来源, 默认采样和块长不同, 均值只在各自表内比较. Qwen3.8-27B 模型卡另给出单张 H200, SGLang, FlashAttention 3, 7 个草稿 token, temperature 1, top-p 0.95, top-k 20,`xhigh` reasoning effort 和最大 4096 新 token 的复现口径.

### 检查点与运行时约束

DFlash2 检查点绑定目标模型的 tokenizer, 完整词表, 共享 embedding/LM head, 目标隐藏层索引, 草稿维度和 block 语义. 当前 Speculators 实现要求 `draft_vocab_size` 等于 verifier 完整词表, 并注明 LM head 需要保持未量化; 这些属于该版本的实现契约.

vLLM PR #52816 已于 2026-08-21 合入主分支. 合入实现要求 DFlash2 使用 V2 model runner; 普通 DFlash 的 V1 proposer 不执行 selector. Z Lab 模型卡示例中, SGLang 参数写 8, vLLM 参数写 7, 对应同一 block size 8, 7 个草稿 token 的语义差异. 具体发行版, 检查点 revision 与参数含义需要按部署 commit 对齐.

**一手与官方实现来源**

1. Inco AI, [DFlash 2: Keep Drafting Parallel](https://inco.ai/blog/dflash2/), 2026-08-18.
2. Jian Chen, Yesheng Liang, Zhijian Liu, [DFlash: Block Diffusion for Flash Speculative Decoding](https://arxiv.org/abs/2602.06036), 2026.
3. Z Lab, [Qwen3.8-27B-DFlash2 模型卡](https://huggingface.co/z-lab/Qwen3.8-27B-DFlash2).
4. Z Lab, [DFlash2 固定源码修订](https://github.com/z-lab/dflash/blob/07ebd93db9f472af339b644bb70221ad8428328a/dflash/model.py).
5. vLLM Speculators, [DFlash2 算法与实验性训练目标](https://docs.vllm.ai/projects/speculators/en/latest/user_guide/algorithms/dflash2/) 与 [实现 API](https://docs.vllm.ai/projects/speculators/en/latest/reference/speculators/models/dflash2/).
6. vLLM, [DFlash2 local convolution + candidate selector, PR #52816](https://github.com/vllm-project/vllm/pull/52816).
7. Yaniv Leviathan, Matan Kalman, Yossi Matias, [Fast Inference from Transformers via Speculative Decoding](https://arxiv.org/abs/2211.17192), ICML 2023.
