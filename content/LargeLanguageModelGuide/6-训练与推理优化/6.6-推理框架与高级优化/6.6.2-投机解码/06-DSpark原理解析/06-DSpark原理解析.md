---
title: "06 · DSpark:半自回归草稿与置信度调度"
category: "推理加速"
published: true
excerpt: "用同一组 16 个待预测槽位解释 DSpark 的并行主干,Markov 修正,接受概率预测,STS 校准与硬件感知验证长度."
tags: ["DSpark", "DeepSpec", "Speculative Decoding", "半自回归", "置信度调度"]
---
# · DSpark: 半自回归草稿与置信度调度

DSpark 在 [DFlash](../04-DFlash原理解析/04-DFlash原理解析.md) 式并行草稿主干之后增加一条很短的顺序链: 重型 Transformer 一次算完整块, 轻量 Markov 或 RNN head 再用已选前驱 token 修正后续位置. 它同时训练置信度头, 估计每个草稿前缀通过目标验证的概率; 服务调度器根据这些概率和 GPU 的实测吞吐曲线, 为不同请求选择不同验证长度.

这两个改动分别作用于草稿质量和验证成本. 半自回归 head 缓解块尾接受率衰减, 置信度调度减少高并发下低价值的目标验证 token.

## 用"我爱"建立完整计算链

假设已验证前缀是"我 爱", 草稿器一次准备 16 个位置. 这里暂把每个汉字和标点视为一个 token, 真实分词结果由目标模型的 tokenizer 决定.

```text
位置:x1 x2 x3 x4 x5 x6 x7 x8 x9 x10 x11 x12 x13 x14 x15 x16
目标:人 工 智 能 , 因 为 它 能  帮  助  我  的  生  活  .
```

并行主干一次产生隐藏状态 $h_1,\ldots,h_{16}$ 与基础 logits $U_1,\ldots,U_{16}$. 每个 $U_k\in\mathbb R^V$ 已经具有当前草稿位置的 token 预测语义; 这个语义来自训练标签对齐, 而非后面的 Markov head.

在第六个位置, 基础 logits 可能把"它"排在"因"之前. 下列 logits 仅用于展示 Markov 修正的计算:

```text
U6["它"] = 3.10
U6["因"] = 2.90
U6["但"] = 1.20
```

第五个位置已经选出逗号后, Markov head 根据前驱 token","生成一份全词表修正量, 使"因"超过"它". 第六个位置选出"因"后, 它又为第七个位置的"为"加分. 重型主干仍只运行一次, 顺序发生在低秩查表, 投影和 token 选择中.

同一轮中, confidence head 还会给每个位置输出条件接受概率. 假设 x6 的原始 confidence 为 $c_6=0.80$, 独立校准集为第六个位置拟合出温度 $T_6=1.25$, 则校准值为

$$
\tilde c_6
=\sigma\! \left(\frac{\operatorname{logit}(0.80)}{1.25}\right)
\approx 0.752.
$$

若前五个位置的校准值依次为 $0.94,0.91,0.88,0.84,0.80$, 前六个草稿全部通过验证的估计概率约为

$$
a_6=0.94\times0.91\times0.88\times0.84\times0.80\times0.752
\approx0.38.
$$

调度器不会只看 x6 的单点置信度, 而是比较 $a_1,a_2,\ldots$ 带来的期望推进量与目标模型的实测 step-per-second 曲线. 低负载时, 增加验证 token 对步频影响较小, 可以保留更长前缀; 处于 CUDA Graph 容量台阶附近时, 多加入一个低存活率位置可能显著降低步频, 调度器会选择较短前缀. 这样,"我爱"的例子从并行 logits, Markov 选词, STS 校准一直连接到实际验证长度.

以下数值用于展示单请求在三个候选验证长度之间的目标计算, 此时目标模型的输入 token 数为 $B=1+\ell$. 设前八个位置的累计存活率为

$$
(a_1, \ldots, a_8)
=(0.940, 0.855, 0.753, 0.632, 0.506, 0.380, 0.266, 0.173).
$$

则 $\ell=4,6,8$ 时的期望推进量分别约为 $4.18,5.07,5.51$. 两种实测 SPS 形状会给出不同选择:

| 验证长度 $\ell$ | $\mathbb E[\tau]$ | 平缓 SPS | $\Theta$ | 容量台阶 SPS | $\Theta$ |
|---: |---: |---: |---: |---: |---: |
| 4 | 4.18 | 100 | 418 | 100 | 418 |
| 6 | 5.07 | 98 | 497 | 92 | **466** |
| 8 | 5.51 | 96 | **529** | 70 | 386 |

在表中的三个候选长度里, 平缓曲线选择 $\ell=8$; 容量台阶曲线在 $\ell=6$ 取得更高吞吐目标. 完整调度会枚举当前容量约束允许的候选长度. 调度器使用同一组置信度, 却会随当时的硬件批处理曲线改变验证长度.

### 为什么并行草稿还需要一小段自回归

纯自回归草稿器能显式读取块内前序 token, 但生成 $\gamma$ 个候选通常需要 $\gamma$ 次草稿前向. 纯并行草稿器一次产生整块, 后部位置却只能基于 mask 隐藏状态和目标上下文, 无法读取块内刚选出的前驱 token. 当上下文存在多种合理延续时, 各位置独立取边缘分布容易拼出不连贯组合.

DSpark 把总草稿时间拆为

$$
T_{\mathrm{draft}}
=T_{\mathrm{parallel}}+T_{\mathrm{sequential}},
\qquad
T_{\mathrm{sequential}}\ll T_{\mathrm{parallel}}.
\tag{1}
$$

并行主干负责上下文建模和全词表基础预测, 顺序 head 只补充块内转移偏置. 这样可以保留大部分并行收益, 同时让后续 token 条件化于实际选择路径.

### 并行主干与标签对齐

DSpark 论文以 DFlash 风格主干实现并行阶段. 目标模型的多层上下文特征经过融合后注入每个草稿层的 Key, Value; 草稿网络共享并冻结目标 embedding 和 LM head. 与原始 DFlash 的块接口相比, DSpark 把 anchor 本身也作为第一个预测位置:

$$
[x_0, m_2, \ldots, m_\gamma]
\xrightarrow{\text{one parallel forward}}
(U_1, \ldots, U_\gamma).
\tag{2}
$$

这里共有 $\gamma$ 个输入位置: 一个 anchor 加 $\gamma-1$ 个 mask, 输出 $\gamma$ 份草稿 logits. 训练标签随接口对齐, 使 $U_k$ 直接预测第 $k$ 个草稿 token. Markov head 随后在这份全词表 logits 上叠加前驱偏好.

对"我 爱"例子,$x_0$ 是"爱",$U_1$ 预测"人". 完成第一个顺序选择后,$x_1=\text{人}$ 再参与 $U_2$ 的修正.

## Markov head 如何修正全词表 logits

设 $x_{k-1}$ 是已经选出的前驱 token. 默认 Markov head 使用低秩词表转移矩阵:

$$
B(x_{k-1}, \cdot)=W_1[x_{k-1}]W_2,
\tag{3}
$$

其中 $W_1\in\mathbb R^{V\times r}$ 是前驱 token embedding 表,$W_2\in\mathbb R^{r\times V}$ 把低维表示投回完整词表, 论文默认 $r=256$. 当前位置的条件分布为

$$
p_k^d(v\mid x_0, x_{<k})
=\operatorname{softmax}_v
\left(U_k(v)+B(x_{k-1}, v)\right).
\tag{4}
$$

因此, 长度为 $\gamma$ 的草稿块形成因果分解

$$
P(X\mid x_0)
=\prod_{k=1}^{\gamma}p_k^d(x_k\mid x_0, x_{<k}).
\tag{5}
$$

在", →因→为"的局部片段中,$W_1[\text{,}]W_2$ 可以提高"因"的 logit; 选出"因"后,$W_1[\text{因}]W_2$ 再提高"为". 每一步都要等前一个 token 被选出, 所以 Markov 修正不是完全并行; 它避免的是重复运行 Draft Transformer.

论文还给出可选 RNN head. RNN 状态汇总块内完整前缀, 并结合前驱 embedding 与并行主干隐藏状态生成修正量. 它比一阶 Markov head 表达力强, 计算与集成也更复杂. 论文在长草稿块上观察到的额外收益有限, 因此默认使用 Markov head.

### 置信度头预测什么

DSpark 为每个位置输出

$$
c_k=\sigma\! \left(w^\top[h_k; W_1[x_{k-1}]]\right).
\tag{6}
$$

$c_k$ 表示在前 $k-1$ 个草稿均已接受的条件下, 第 $k$ 个草稿也通过目标验证的概率. 它不是单次 rollout 的 0/1 标签. 训练目标直接使用目标分布 $p_k^t$ 与实际草稿分布 $p_k^d$ 的重叠:

$$
c_k^*
=1-\frac12\left\|p_k^d-p_k^t\right\|_1
=\sum_v\min\left(p_k^d(v), p_k^t(v)\right).
\tag{7}
$$

右侧正是标准投机采样的期望单步接受概率. 调度器使用校准后的 $\tilde c_k$; 前 $j$ 个草稿全部存活的估计概率为

$$
a_j=\prod_{i=1}^{j}\tilde c_i,
\tag{8}
$$

那么验证长度为 $\ell$ 时, 每轮期望推进 token 数为

$$
\mathbb E[\tau]
=1+\sum_{j=1}^{\ell}a_j,
\tag{9}
$$

其中常数 1 表示首次拒绝时的 correction 或整块接受后的 bonus; EOS 与剩余长度预算会截断该期望.

### STS 为什么按位置校准

调度器使用 $a_j$ 估算一整段前缀的收益. 即使每个 $c_k$ 只有小幅高估, 连乘也会显著高估长前缀存活率. 排序正确不足以支持吞吐计算, 概率的绝对刻度也需要准确.

Sequential Temperature Scaling(STS)在独立校准集上从左到右拟合每个位置的温度:

$$
\tilde c_k
=\sigma\! \left(\frac{\operatorname{logit}(c_k)}{T_k}\right).
$$

处理第 $k$ 个位置时, 前面位置的温度保持固定, 并以累积概率的 Expected Calibration Error 为目标做一维搜索. 温度缩放保留同一位置内不同样本的置信排序, 同时让经验存活率与 $\prod_{i\le k}\tilde c_i$ 更接近.

更换目标权重, 草稿 checkpoint, 采样模式或数据域会改变 $p^d$ 与 $p^t$ 的重叠, 原有温度也可能失效. STS 参数属于模型与流量分布的一部分.

## 硬件感知前缀调度

设当前有 $R$ 个活跃请求, 请求 $r$ 的验证长度为 $\ell_r$. 目标模型本轮处理的 token batch 近似为

$$
B=\sum_{r=1}^{R}(1+\ell_r),
\tag{10}
$$

期望输出推进量为

$$
\tau_{\mathrm{total}}
=\sum_{r=1}^{R}
\left(1+\sum_{j=1}^{\ell_r}a_{r, j}\right).
\tag{11}
$$

引擎预先测量 batch token 数为 $B$ 时的 step-per-second 曲线 $\mathrm{SPS}(B)$. 调度器最大化

$$
\Theta(B)=\tau_{\mathrm{total}}\cdot\mathrm{SPS}(B).
\tag{12}
$$

算法把所有候选前缀扩展 $(r,j)$ 按 $a_{r,j}$ 从高到低排序, 并逐个加入验证 batch. 固定 $B$ 时, 这个顺序优先保留期望回报最高的 token; 加入新 token 后, 式(12)同时反映期望推进量增加与引擎步频下降.

同步算法沿贪心扩展序列逐步增加验证 token, 并在目标函数 $\Theta$ 首次不再上升时停止; 这一提前停止要求 $\Theta$ 沿该序列呈单峰. 真实 GPU 的 CUDA Graph bucket, 并行通信和调度会让 SPS 曲线出现台阶或局部谷值, 进而使 $\Theta$ 不再单峰.

生产异步版本把"决定容量"和"选择当前候选"分开: 两步之前可用的 confidence 用于确定本轮动态 top-$K$ 容量, 最新的累积 confidence 仍用于给当前候选排序. 搜索不再在第一次下降时提前停止, 而是在台阶状 SPS 曲线上比较完整候选容量. 两步因果隔离使容量 $K$ 与当前 token realization 分离, 避免用 $x_{r,k}$ 自身决定是否验证位置 $k$.

### 训练目标

目标模型, 共享 embedding 与共享 LM head 保持冻结; 并行草稿主干, Markov/RNN head 与置信度头参与训练. 位置权重

$$
w_k=\exp\! \left(-\frac{k-1}{\gamma}\right)
\tag{13}
$$

强调更影响连续接受前缀的早部位置. 联合损失为

$$
\mathcal L
=\alpha_{\mathrm{ce}}\mathcal L_{\mathrm{ce}}
+\alpha_{\mathrm{tv}}\mathcal L_{\mathrm{tv}}
+\alpha_{\mathrm{conf}}\mathcal L_{\mathrm{conf}},
\tag{14}
$$

其中

$$
\begin{aligned}
\mathcal L_{\mathrm{ce}}
&=-\sum_k w_k\log p_k^d(x_k^*), \\
\mathcal L_{\mathrm{tv}}
&=\sum_k w_k\lVert p_k^d-p_k^t\rVert_1, \\
\mathcal L_{\mathrm{conf}}
&=-\sum_k w_k
\left[c_k^*\log c_k+(1-c_k^*)\log(1-c_k)\right].
\end{aligned}
\tag{15}
$$

论文默认 $(\alpha_{\mathrm{ce}},\alpha_{\mathrm{tv}},\alpha_{\mathrm{conf}})=(0.1,0.9,1.0)$. 交叉熵学习真实 token, TV 项直接拉近草稿与目标分布, 置信 BCE 学习式(7)的软接受率. 式(15)的 $\mathcal L_{\mathrm{tv}}$ 使用未乘 $1/2$ 的 $L_1$ 距离; 严格的总变差距离是它的一半, 两者在损失中只差一个常数因子.

论文记号把位置衰减写成式(13). 当前 DeepSpec 的 Qwen3-4B 配置将 `block_size` 设为 7, 同时把独立参数 `loss_decay_gamma` 设为 4.0, 代码实际使用 $\exp(-\mathrm{position}/4)$; 三个损失项分别按加权有效 token 数归一化, 再以 $0.1/0.9/1.0$ 合并. 复现实验时需要同时读取块长与损失衰减参数, 不能默认二者相等.

DeepSpec 提供数据准备, 目标隐藏状态缓存, DSpark/DFlash/Eagle3 训练和接受长度评估. 已发布配置覆盖 Qwen3 与 Gemma4 的若干规模. 仓库给出的 Qwen3-4B 默认数据流程约需 38 TB 目标隐藏状态缓存; 完整目标 logits 在草稿 worker 的采样位置由共享 LM head 本地投影. 实际容量随数据量, 序列长度, 隐藏维度与捕获层数变化. 领域, thinking 模式或目标模型变化通常需要重新生成数据并适配草稿器.

## 分布保持与动态验证长度

DSpark 的置信度只选择"送多少草稿给目标模型验证". 真正的 token 接受仍使用实际目标分布 $p_k^t$ 与 Markov/RNN 修正后的实际草稿分布 $p_k^d$:

$$
\alpha_k(x_k)=\min\! \left(1, \frac{p_k^t(x_k)}{p_k^d(x_k)}\right).
\tag{16}
$$

首次拒绝时, 从 $[p_k^t-p_k^d]_+$ 的归一化分布采样 correction. 动态前缀长度还要满足 non-anticipating 条件: 事件 $\ell_r\ge k$ 必须由采样 $x_{r,k}$ 之前可见的信息决定, 可以依赖 $x_{r,<k}$, 不能依赖 $x_{r,k}$ 本身. 满足这一条件时, 缩短验证前缀只改变计算预算, 不改变目标输出分布.

完整证明, EOS, bonus 与 KV 回滚见 [6.6.2.5 投机采样数学证明与参考实现](../07-投机采样数学证明与参考实现/07-投机采样数学证明与参考实现.md).

### 论文结果与适用范围

论文在 Qwen3-4B/8B/14B 与 Gemma4-12B 上, 用统一训练框架比较 DSpark, DFlash 与 Eagle3. 主结果采用 block size 7, temperature 1.0, non-thinking, 并关闭 confidence scheduler; accepted length 包含 bonus token. 对三个 Qwen3 目标模型, DSpark 的宏平均接受长度相对 Eagle3 分别提高 30.9%, 26.7%, 30.0%, 相对 DFlash 分别提高 16.3%, 18.4%, 18.3%.

论文还测量 Qwen3-4B 在 batch 128, 上下文长度 512/1024/2048/4096 下的草稿周期. 图中的总草稿输入长度为 4, 8, 12, 16, 包含一个 anchor, 对应 proposal length $\gamma=3,7,11,15$; DSpark 相对 DFlash 的整轮时延增加约 0.2%–1.3%. 这项结果说明轻量顺序 head 在该硬件与配置中的额外成本较小, 不能直接外推到其他词表, kernel 或并发.

DSpark 论文报告其部署在 DeepSeek-V4 Preview 服务系统中. 与先前 MTP-1 基线在匹配总吞吐容量下比较, 论文给出的每用户生成速度提升为 V4-Flash 60%–85%, V4-Pro 57%–78%. 更严格 SLA 下的高比例结果对应基线接近容量悬崖的区域, 表示服务 Pareto 前沿扩展, 不是单请求固定倍数.

DeepSpec 开源了数据, 训练与评估流程, 但没有包含论文生产服务栈中的全部 HAI-LLM, 异步调度与定制 kernel; 线上速度区间因此不能由公开仓库直接复现.

### 代价与方法边界

| 维度 | DSpark 的收益 | 代价或条件 |
|---|---|---|
| 草稿块内依赖 | 前驱 token 修正后续全词表分布 | 在线选择仍有轻量顺序链 |
| 长块质量 | 缓解纯并行草稿的 suffix decay | 并行主干无论最终验证多长都先算完整块 |
| 验证预算 | 按请求置信度与当前负载分配长度 | 依赖可靠校准和目标引擎的 SPS profiling |
| 目标分布保持 | 标准接受—校正规则保持无损 | 验证器必须取得修正后的实际 $p^d$ |
| 模型迁移 | 可为新目标重新训练草稿器 | checkpoint, tokenizer, 采样模式和数据域强相关 |
| 开源复现 | DeepSpec 覆盖数据, 训练和接受率评估 | 目标缓存与生产系统复现成本较高 |

[DFlash2](../05-DFlash2原理解析/05-DFlash2原理解析.md) 采用另一条路线: 局部卷积改善候选生成, top-$K$ selector 在小候选图上建模相邻 token; DSpark 则用前驱 token 修正完整词表, 并把置信度直接接入验证调度.

**一手来源**

1. Xin Cheng et al., [DSpark: Confidence-Scheduled Speculative Decoding with Semi-Autoregressive Generation](https://arxiv.org/abs/2607.05147), arXiv: 2607.05147v1, 2026-07-06.
2. DeepSeek-AI, [DeepSpec](https://github.com/deepseek-ai/DeepSpec).
3. DeepSpec, [Qwen3-4B DSpark 配置](https://github.com/deepseek-ai/DeepSpec/blob/main/config/dspark/dspark_qwen3_4b.py) 与 [损失实现](https://github.com/deepseek-ai/DeepSpec/blob/main/deepspec/modeling/dspark/loss.py).
4. DeepSpec, [训练数据与目标隐藏状态缓存说明](https://github.com/deepseek-ai/DeepSpec/blob/main/scripts/data/README.md).
5. DeepSeek, [DeepSeek-V4 Preview: Entering the Era of Affordable Million-Token Context](https://deepseek.com/en/news/v4-preview/), 2026-04-24.
