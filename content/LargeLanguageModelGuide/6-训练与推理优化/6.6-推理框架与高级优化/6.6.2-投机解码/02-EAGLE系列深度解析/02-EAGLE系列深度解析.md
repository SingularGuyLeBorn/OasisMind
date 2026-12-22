---
title: "02 · 6-训练与推理优化/6.6-推理框架与高级优化/6.6.2-投机解码/02-EAGLE系列深度解析"
published: true
excerpt: "传统投机采样(Medusa、Lookahead)在Token层面进行草稿预测. EAGLE-1的核心创新是将预测目标从\"下一个Token\"转向\"下一个特征\"——具体而言, 是目标模型倒数第二层(second-to-top-layer)的隐藏状态."
---
# EAGLE系列深度解析, 从特征级自回归到动态草稿树

> 来源: 知乎专栏 (https://zhuanlan.zhihu.com/p/1955546570167661109)
> 标签: #EAGLE #投机解码 #SpeculativeDecoding #特征级自回归 #草稿树

## EAGLE-1, 特征级自回归的奠基

### 核心洞察

传统投机采样(Medusa, Lookahead)在Token层面进行草稿预测. EAGLE-1的核心创新是将预测目标从"下一个Token"转向"下一个特征"——具体而言, 是目标模型倒数第二层(second-to-top-layer)的隐藏状态.

**为什么特征比Token更易预测?**

Token分布具有高度离散性和随机性(尤其是温度T>0时), 而特征(隐藏状态)位于高维连续空间, 其时间演化具有更强的确定性和平滑性. EAGLE-1的实验证明, 在Vicuna 33B和LLaMA2-Chat 70B上, 特征级预测的加速比达到2.7x-3.5x, 显著优于Medusa的1.64x和Lookahead的1.94x.

**特征不确定性问题**

特征级预测面临一个根本挑战: 目标模型的采样随机性导致特征序列分叉.

假设当前特征为 $f_{i}$, 目标模型采样得到 token $t_{i+1}$ 后, 下一个特征 $f_{i+1}$ 依赖于 $t_{i+1}$. 如果草稿模型仅基于 $f_{i}$ 预测 $f_{i+1}$, 它无法预知会采样到哪个 $t_{i+1}$, 从而引入不确定性.

**解决方案 Feature & Shifted-Token 机制**

草稿模型的输入为前一时刻特征 $f_{i}$ 和当前时刻已采样的 token $t_{i+1}$:

$$
f_{i+1} = \text{Draft\_Model}(f_i, t_{i+1})
$$

这消除了不确定性——草稿模型明确知道哪个Token被采样, 从而精确预测对应的后续特征.

**训练目标**

EAGLE-1采用双损失联合优化:

$$
\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{reg}} + \mathcal{L}_{\text{cls}}
$$

- **回归损失**: Smooth L1损失约束特征预测精度
$$
\mathcal{L}_{\text{reg}} = \text{SmoothL1}(f_{i+1}, \hat{f}_{i+1})
$$
- **分类损失**: 交叉熵损失约束最终Token分布
$$
\mathcal{L}_{\text{cls}} = \text{CrossEntropy}(P_{i+2}, \hat{P}_{i+2})
$$

消融实验验证: Feature&Shifted-token机制(2.8x)> 纯Feature(1.9x)> 纯Token(1.5x).

**EAGLE-2: 动态草稿树与上下文感知**

### 静态草稿树的局限

EAGLE-1采用固定树形结构的草稿树进行批量验证. 但EAGLE-2的关键观察是: **Token接受率是上下文相关的, 而非仅位置相关**.

实验数据显示, 同一位置P1-P6的Token接受率在不同查询间波动很大. 静态树结构会造成资源浪费——为低接受率位置分配的计算预算被无效消耗.

**置信度分数与接受率的关联**

EAGLE-2发现草稿模型的置信度分数与实际接受率高度正相关. 这意味着可以用低成本的置信度分数近似接受率, 从而动态调整草稿树结构.

**动态草稿树机制**

**扩展阶段(Expansion Phase)**:
选择当前层中全局接受率最高(通过置信度分数近似)的Top-k节点进行扩展, 而非固定扩展所有节点.

**重排序阶段(Reranking Phase)**:
从所有候选节点选择全局最优的Token序列, 而非仅局部最优.

### 性能提升

| 模型 | 方法 | Speedup (T=0) | 平均接受长度τ (T=0) | Speedup (T=1) | τ (T=1) |
|------|------|--------------|-------------------|--------------|---------|
| Vicuna 13B | EAGLE | 3.07x | 3.98 | 2.32x | 3.20 |
| Vicuna 13B | EAGLE-2 | 4.26x | 4.83 | 3.80x | 4.40 |
| LLaMA2-Chat 70B | EAGLE | 3.01x | 3.81 | 2.68x | 3.45 |
| LLaMA2-Chat 70B | EAGLE-2 | 3.51x | 4.48 | 3.92x | 4.51 |

EAGLE-2在T=1(高随机性)时提升尤为显著: LLaMA2-Chat 70B从2.68x提升至3.92x, 证明动态树结构对温度敏感场景的关键价值.

## EAGLE-3, 训练时测试与数据扩展瓶颈突破

**数据扩展瓶颈**

EAGLE-1/2的草稿模型训练存在"数据扩展瓶颈": 随着训练数据增加, 草稿模型的接受率提升趋缓. EAGLE-3 把瓶颈归因到特征回归约束: 强制草稿精确复现目标模型的特征 $g$, 限制了模型容量随数据扩展的能力. 解法是拿掉特征预测损失, 只保留 token 预测损失, 并把目标模型低/中/高三层的特征拼接成 $g$ 作为预测目标.

### 训练时测试(Training-Time Test)

EAGLE-3引入 training-time test: 训练时把草稿模型自己的输出 $a$ 当作下一步的输入, 模拟推理阶段「目标模型的下一步特征还没算出来」的真实条件, 让草稿在训练时就适应这种输入偏移. 草稿模型本身简化为一层 decoder; 动态草稿树沿用 EAGLE-2 的实现, 默认树深从 6 增加到 8.

### 性能突破

按 EAGLE-3 论文([arXiv:2503.01840](https://arxiv.org/abs/2503.01840))报告: 相对 EAGLE-2 约 1.4x 延迟改善(batch size 1); 在 SGLang 上 batch 64 时吞吐相对 EAGLE-2 约 1.38x; 各场景加速比最高约 6.5x.

## 三种投机解码范式对比

| 维度 | Medusa | Lookahead | EAGLE系列 |
|------|--------|-----------|----------|
| 预测层级 | Token | Token | 特征+Token |
| 草稿结构 | 静态树 | 窗口 | 动态树(EAGLE-2+) |
| 训练目标 | 分类 | 分类 | 回归+分类(EAGLE-1/2), 纯分类(EAGLE-3) |
| 温度敏感性 | 高(T>1时退化) | 中 | 低(EAGLE-2/3显著改善) |
| 与模型耦合 | 需修改目标模型 | 无需修改 | 无需修改目标模型 |
| 典型加速比 | 1.5-2.0x | 1.5-2.5x | 2.5-4.0x(EAGLE-3) |

**部署要点与失效模式**

**部署配置建议**

| 场景 | 推荐配置 | 预期加速 |
|------|---------|---------|
| 高并发API (T=0) | EAGLE-2, 树宽4-8 | 3.0-3.5x |
| 创意生成 (T=0.7-1.0) | EAGLE-3, 树宽8-16 | 2.5-3.5x |
| 长文档摘要 | EAGLE-2/3, 配合StreamingLLM | 3.0-4.0x |
| 边缘设备 (显存<16GB) | EAGLE-1, 小型草稿模型 | 1.5-2.0x |

**失效模式**

| 场景 | 症状 | 根因 | 缓解 |
|------|------|------|------|
| 极短序列 (<50 tokens) | 加速比<1.2x | 草稿生成开销占比过高 | 框架自动回退无投机解码 |
| 高多样性生成 (T>1.2) | EAGLE-1加速比<1.5x | Token随机性导致特征分叉严重 | 升级至EAGLE-3 |
| 代码生成 (确定性输出) | 接受率波动大 | 草稿模型对代码模式学习不足 | 代码专用微调草稿模型 |
| 多轮对话上下文切换 | 首token延迟增加 | 草稿树需重新构建 | 缓存历史草稿树结构 |

## 参考文献

1. Li, X., et al. (2024). EAGLE: Speculative Sampling Requires Rethinking Feature Uncertainty. arXiv: 2401.15077.
2. Li, X., et al. (2024). EAGLE-2: Faster Inference of Language Models with Dynamic Draft Trees. arXiv: 2406.16858.
3. Li, X., et al. (2025). EAGLE-3: Scaling up Inference of Language Models via Training-Time Test. arXiv: 2503.01840.
4. SGLang Documentation. EAGLE Decoding. https://docs.sglang.ai/advanced_features/speculative_decoding.html

## 与 Kimi K3 / V4 的关系

Kimi K3 把预训练用的 MTP 模块微调成 EAGLE-3 风格的 draft, 融合 AttnRes 的第 1, 1/4 处与最后块, 训练损失用直接优化接受率的 $\mathcal{L}_{\mathrm{LK}}$(见 [2.8.1](../../../../2-核心原理与架构/2.8-其他架构方向/2.8.1-多Token预测MTP/2.8.1-多Token预测MTP.md)). K2 之后的 V4 沿用的 MTP 与 V3 相同, 不走这条微调路线. 投机解码的全景图见 [6.6.2](../6.6.2-投机解码.md).
