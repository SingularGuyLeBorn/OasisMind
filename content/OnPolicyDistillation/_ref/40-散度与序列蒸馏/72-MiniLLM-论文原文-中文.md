# MiniLLM 论文全文中译

> 原文：MiniLLM: Knowledge Distillation of Large Language Models
> Gu et al.（Microsoft 等），arXiv:2306.08543，ICLR 2024
> 中文全译，公式与数字保持原文。

## 摘要

知识蒸馏（KD）是降低大语言模型（LLM）高计算需求的有前途技术。然而，以往的 KD 方法主要用于白盒分类模型，或训练小模型模仿 ChatGPT 这类黑盒模型 API。如何有效地把白盒 LLM 的知识蒸馏进小模型仍缺乏探索，而随着开源 LLM 的繁荣，这变得越来越重要。本文提出一种把 LLM 蒸馏进更小语言模型的 KD 方法。我们首先把标准 KD 方法中的 forward Kullback-Leibler 散度（KLD）目标换成 reverse KLD——它更适合生成式语言模型的 KD——以防止学生模型高估教师分布的低概率区域。随后，我们推导了一种有效的 on-policy 优化方法来学习这一目标。所得学生模型命名为 MiniLLM。在指令遵循设置下的大量实验表明，MiniLLM 比基线生成更精确的回答，具有更高的整体质量、更低的 exposure bias（暴露偏差）、更好的校准和更强的长文本生成性能。我们的方法可扩展到 120M 到 13B 参数的不同模型家族。代码、数据与模型检查点见 https://github.com/microsoft/LMOps/tree/main/minillm

**图 1**：MiniLLM 与序列级 KD（SeqKD）在评测集上 GPT-4 反馈平均分的对比。左：GPT-2-1.5B 为教师，GPT-2 125M/340M/760M 为学生；中：GPT-J 6B 为教师，GPT-2 760M/1.5B 与 GPT-Neo 2.7B 为学生；右：OPT 13B 为教师，OPT 1.3B/2.7B/6.7B 为学生。

## 1 引言

随着大语言模型的快速发展，降低其高计算资源需求的常用技术是知识蒸馏（KD）：用大教师模型的监督训练小 student 模型。常用的 KD 有两类：黑盒 KD——只能访问教师生成的文本；白盒 KD——还能获得教师模型的输出分布或中间隐状态。近来，黑盒 KD 在「用 LLM API 生成的 prompt-回答对微调小模型」上展示了很好的效果。随着更多开源 LLM 的出现，白盒 KD 对研究界和工业界都更有价值，因为学生能从教师的输出分布与隐状态获得更好的信号，从而可能达到更高性能。然而，白盒 KD 的研究大多针对小型（远小于 1B 参数）语言理解模型，LLM 的白盒 KD 尚待探索。

本文研究教师模型输出分布可用的 LLM 白盒 KD。我们认为：对于以生成方式执行任务的 LLM，标准 KD 目标并非最优。给定教师分布 $p(\bm y|\bm x)$ 与参数化为 $\theta$ 的学生分布 $q_\theta(\bm y|\bm x)$，标准 KD 目标（包括序列级模型的若干变体）本质上是最小化近似的 forward KLD，即 $\operatorname{KL}[p\|q_\theta]$，迫使 $q_\theta$ 覆盖 $p$ 的所有模态。对文本分类任务这很好用，因为输出空间通常只有有限个类别，$p$ 与 $q_\theta$ 的模态都很少。然而对开放式文本生成任务（LLM 应用的常见情形），输出空间复杂得多，而且由于模型容量有限，$p(\bm y|\bm x)$ 包含的模态可能比 $q_\theta(\bm y|\bm x)$ 能表达的多得多。最小化 forward KLD 会使 $q_\theta$ 给 $p$ 的空白区域分配不合理的高概率，并在自由生成时产生在 $p$ 下极不可能的样本。

**图 2**：玩具实验——用单个高斯分布拟合高斯混合分布，分别使用 forward KLD 与 reverse KLD。

为缓解这一问题，我们提出最小化 reverse KLD $\operatorname{KL}[q_\theta\|p]$——它在计算机视觉与强化学习中被广泛使用。与 $\operatorname{KL}[p\|q_\theta]$ 相比，最小化 $\operatorname{KL}[q_\theta\|p]$ 使 $q_\theta$ 寻找 $p$ 的主要模态，并给 $p$ 的空白区域分配低概率（见图 2 与 2.1 节讨论）。在文本生成中，这意味着学生避免学习教师分布中过多的长尾变体，而专注于生成正确性——这对要求真实性与可靠性的实际场景至关重要。

为优化 $\min_\theta\operatorname{KL}[q_\theta\|p]$，如 2.2 节所示，我们用策略梯度（Policy Gradient）推导其梯度，并采用 on-policy 训练方法。为进一步稳定和加速训练，我们提出：(1) 单步分解以降低方差；(2) 教师混合采样以缓解 reward hacking；(3) 长度归一化以消除长度偏置。最后，我们在 2.3 节给出整体 KD 算法。

我们的学生模型命名为 MiniLLM，表示该方法适合压缩大型（生成式）语言模型。我们把方法应用到多种生成式语言模型，规模从 120M 到 13B，在覆盖大量 NLP 任务的指令遵循设置下评估。用 5 个数据集，以 Rouge-L、GPT-4 反馈和人工评判进行评测。实验表明 MiniLLM 在所有数据集上一致优于标准 KD 基线，并能从 120M 到 13B 良好扩展（见图 1）。更多分析显示 MiniLLM 具有更低的暴露偏差、更好的校准和更高的长回答生成性能，且多样性损失可忽略。

## 2 方法

我们考虑条件文本生成：模型在从分布 $p_{\bm x}$ 采样的 prompt $\bm x$ 条件下生成回答 $\bm y=\{y_t\}_{t=1}^T$——这是 LLM 执行任务的典型方式。我们把 KD 形式化为一个优化问题：最小化固定教师模型分布 $p(\bm y|\bm x)$ 与参数化为 $\theta$ 的学生模型分布 $q_\theta(\bm y|\bm x)$ 之间的差异。标准 KD 方法近似最小化 forward KLD：

$$
\operatorname{KL}[p\|q_\theta]=\mathop{\mathbb E}_{\bm x\sim p_{\bm x},\,\bm y\sim p'}\log\frac{p(\bm y|\bm x)}{q_\theta(\bm y|\bm x)},
$$

其中 $p'$ 可以是真实数据分布（词级 KD）或教师分布 $p$（序列级 KD）。尽管被广泛使用，$\operatorname{KL}[p\|q_\theta]$ 在文本生成任务中倾向于高估 $p$ 的空白区域——当 $q_\theta$ 表达力不足时。LLM 的 KD 正属于这种情形：LLM 以生成方式执行任务，低容量学生模型无法完美模仿教师模型或人类的复杂文本生成分布。

### 2.1 MiniLLM：用 Reverse KLD 做知识蒸馏

我们把最小化学生与教师模型分布之间的 reverse KLD 作为 MiniLLM 的学习目标：

$$
\theta=\arg\min_\theta\mathcal L(\theta)=\arg\min_\theta\operatorname{KL}[q_\theta\|p]
=\arg\min_\theta\left[-\mathop{\mathbb E}_{\bm x\sim p_{\bm x},\,\bm y\sim q_\theta}\log\frac{p(\bm y|\bm x)}{q_\theta(\bm y|\bm x)}\right]. \tag{1}
$$

最小化 reverse KLD 已被证明会在生成建模中导致 mode-seeking 行为：$q_\theta$ 给 $p$ 的大模态分配高概率并忽略小模态（图 2 的玩具实验有示意）。本文首次在 LLM 文本生成的 KD 中研究这一性质。最小化 forward KLD 会使 $q_\theta$ 把大概率质量放在 $p$ 的零概率区域上——实践中对应生成低质量文本；而 reverse KLD 聚焦 $p$ 的主要模态，这对确保文本生成的正确性与忠实性至关重要。

如图 3 所示，与最小化 forward KLD 的序列级 KD 不同，最小化 reverse KLD 的 MiniLLM 不强迫 $q_\theta$ 拟合从教师分布 $p$ 采样的所有 $\bm y$；相反，它鼓励学生在自己能力范围内生成教师更偏好的样本——这更可能做到。有趣的是，我们还发现可以从逆强化学习的角度理解 MiniLLM，相关推导见附录 A.1。

**图 3**：序列级 KD（左）与 MiniLLM（右）的对比。序列级 KD 强迫学生记住教师模型生成的所有样本，而 MiniLLM 用教师模型的反馈改进自己生成的文本。

### 2.2 On-Policy 蒸馏的梯度推导

我们注意到，式 (1) 目标函数 $\mathcal L(\theta)$ 的梯度可以用策略梯度定理推导，用于 on-policy 优化：

$$
\nabla\mathcal L(\theta)=-\mathop{\mathbb E}_{\bm x\sim p_{\bm x},\,\bm y\sim q_\theta(\cdot|\bm x)}\sum_{t=1}^{T}(R_t-1)\nabla\log q_\theta(y_t|\bm y_{<t},\bm x), \tag{2}
$$

其中 $T=|\bm y|$，而

$$
R_t=\sum_{t'=t}^{T}\log\frac{p(y_{t'}|\bm y_{<t'},\bm x)}{q_\theta(y_{t'}|\bm y_{<t'},\bm x)}
$$

是 $r_{t'}=\log\frac{p(y_{t'}|\bm y_{<t'},\bm x)}{q_\theta(y_{t'}|\bm y_{<t'},\bm x)}$ 的累积，$r_{t'}$ 度量每一步生成的质量。直观地说，提高 $p(y_{t'}|\bm y_{<t'},\bm x)$ 使生成文本在教师分布下有更高概率，同时降低 $q_\theta(y_{t'}|\bm y_{<t'},\bm x)$ 又保持多样性。式 (2) 的期望用蒙特卡洛采样计算，完整推导见附录 A.2。

然而，策略梯度方差高，且存在 reward hacking 问题。此外，我们注意到 $R_t$ 偏好短句，会导致学生模型输出空回答。因此，我们提出三种策略来缓解这些问题。

**单步分解（Single-Step Decomposition）**。已有研究发现，单步生成质量 $r_t$ 对训练方差至关重要，因为前面 token 的误差会沿整句累积。为更关注 $r_t$，我们重写 $\nabla\mathcal L(\theta)$，把 $r_t$ 从 $R_t$ 中分解出来，直接计算 $\mathbb E_{y_t\sim q_\theta(t)}[r_t]$ 的梯度（完整推导见附录 A.3）：

$$
\nabla\mathcal L(\theta)=\mathbb E\Big[-\sum_{t=1}^{T}\nabla\mathbb E_{y_t\sim q_\theta(t)}[r_t]\Big]+\mathbb E\Big[-\sum_{t=1}^{T}R_{t+1}\nabla\log q_\theta(y_t|\bm y_{<t},\bm x)\Big]
=(\nabla\mathcal L)_{\text{Single}}+(\nabla\mathcal L)_{\text{Long}}, \tag{3}
$$

其中 $q_\theta(t)=q_\theta(\cdot|\bm y_{<t},\bm x)$。注意 $\mathbb E_{y_t\sim q_\theta(t)}[r_t]$ 可以直接对词表求和计算，无需蒙特卡洛采样，且对 $\theta$ 可导。这一分解给出更精确、更高效的单步生成质量估计，降低训练方差并加速收敛。

**教师混合采样（Teacher-Mixed Sampling）**。我们观察到用式 (2) 训练时出现 reward hacking：$q_\theta$ 在采样时有时产生退化的句子 $\bm y$（如重复短语），而教师给它们高分——小模型尤其明显。为构造更好的采样分布，我们在每个时间步混合教师与学生分布：

$$
\widetilde p(y_t|\bm y_{<t},\bm x)=\alpha\cdot p(y_t|\bm y_{<t},\bm x)+(1-\alpha)\cdot q_\theta(y_t|\bm y_{<t},\bm x), \tag{4}
$$

其中 $\alpha$ 控制教师混入的强度。从 $\widetilde p$ 采样借助教师抑制低质量生成，缓解 reward hacking。我们用重要性采样重写 $(\nabla\mathcal L)_{\text{Single}}$ 与 $(\nabla\mathcal L)_{\text{Long}}$，得到梯度的无偏估计：

$$
(\nabla\mathcal L)_{\text{Single}}=-\mathbb E\Big[\sum_{t=1}^{T}w_t\nabla\mathbb E_{y_t\sim q_\theta(t)}[r_t]\Big], \tag{5}
$$

$$
(\nabla\mathcal L)_{\text{Long}}=-\mathbb E\Big[\sum_{t=1}^{T}w_tR_{t+1}\nabla\log q_\theta(y_t|\bm y_{<t},\bm x)\Big],
$$

其中 $w_t=\prod_{t'=1}^{t}\frac{q_\theta(y_{t'}|\bm y_{<t'},\bm x)}{\widetilde p(y_{t'}|\bm y_{<t'},\bm x)}$ 是重要性权重。然而 $w_t$ 在实践中带来高方差，因为它要求把逐 token 重要性权重跨多个时间步连乘，每步的方差会累积。因此，我们近似取 $w_t\approx\frac{q_\theta(y_t|\bm y_{<t},\bm x)}{\widetilde p(y_t|\bm y_{<t},\bm x)}$ 来降低式 (5) 估计器的方差。

**长度归一化（Length Normalization）**。我们发现长序列倾向于有较小的 $R_{t+1}$，这会鼓励模型产生短回答。因此，我们对式 (3) 中的 $R_{t+1}$ 加长度归一化：

$$
R^{\text{Norm}}_{t+1}=\frac{1}{T-t-1}\sum_{t'=t+1}^{T}\log\frac{p(y_{t'}|\bm y_{<t'},\bm x)}{q_\theta(y_{t'}|\bm y_{<t'},\bm x)}. \tag{6}
$$

**小结**。综合上述策略，最终优化梯度为

$$
\nabla\mathcal L(\theta)=-\mathbb E\Big[\sum_{t=1}^{T}w_t\Big[\underbrace{\nabla\sum_{y'\in V}q_\theta(y'|\bm y_{<t},\bm x)\log\frac{p(y'|\bm y_{<t},\bm x)}{q_\theta(y'|\bm y_{<t},\bm x)}}_{(\nabla\mathcal L)_{\text{Single}}\text{ 部分}}+\underbrace{R_{t+1}^{\text{Norm}}\frac{\nabla q_\theta(y_t|\bm y_{<t},\bm x)}{q_\theta(y_t|\bm y_{<t},\bm x)}}_{(\nabla\mathcal L)_{\text{Long}}^{\text{Norm}}\text{ 部分}}\Big]\Big], \tag{7}
$$

其中 $V$ 是语言模型的词表大小，$(\nabla\mathcal L)_{\text{Long}}^{\text{Norm}}$ 是把 $R_{t+1}$ 换成 $R_{t+1}^{\text{Norm}}$ 的 $(\nabla\mathcal L)_{\text{Long}}$。

### 2.3 训练算法

我们从在长文档语料 $\mathcal D_{\text{PT}}$ 上预训练的学生模型出发。算法 1 通过任务数据集 $\mathcal D$ 与教师模型的监督来适配学生模型——教师可以是在 $\mathcal D$ 上微调的 LLM，或具有良好任务泛化能力的模型。训练算法中，先在 $\mathcal D$ 上微调学生模型，选损失最低的检查点作为后续训练的初始化。然后按式 (5) 与式 (6) 计算梯度 $(\nabla\mathcal L)_{\text{Single}}$ 与 $(\nabla\mathcal L)_{\text{Long}}^{\text{Norm}}$，并加入 clipping 策略进一步提高稳定性。与已有工作相同，我们加入语言建模损失 $\mathcal L_{\text{PT}}=-\mathbb E_{\bm d\sim\mathcal D_{\text{PT}}}\log q_\theta(\bm d)$ 以保持模型在经典 NLP 基准上的性能。学生模型最终用这些梯度的组合更新。

## 3 实验

### 3.1 实验设置

我们以指令遵循为条件文本生成任务：模型被训练按指令生成回答。先在由指令-回答对组成的数据集 $\mathcal D$ 上微调一个大模型作为教师，然后比较不同 KD 方法在 $\mathcal D$ 上学生的指令遵循表现。

**基座模型。** 学生模型来自三个模型家族的不同规模：GPT-2（120M、340M、760M）、OPT（1.3B、2.7B、6.7B）和 LLaMA（7B）。各家族的教师分别为 GPT-2-1.5B、OPT-13B 和 LLaMA-13B，这些模型事先在 $\mathcal D$ 上微调。附录 C.1 还给出了用 GPT-J 作教师的结果。

**训练。** 训练数据来自 databricks-dolly-15K，含 1.5 万条人工撰写的指令-回答对。过滤掉超过模型上下文长度的样本后，随机划出 1K 验证、0.5K 测试，剩余约 12.5K 用于训练。$\mathcal D_{\text{PT}}$ 对 GPT-2 家族用 OpenWebText，其他模型用 RoBERTa 训练语料。式 (4) 的教师混入强度 $\alpha=0.2$ 贯穿所有实验。我们用验证集 Rouge-L 分数搜索超参数，因为它比验证损失更符合人类偏好。更多细节见附录 B.1。

**评测。** 在五个指令遵循数据集上评测：DollyEval（从 dolly-15k 划出的 500 样本测试集）；SelfInst（252 条面向用户的指令）；VicunaEval（Vicuna 评测的 80 个难题）；S-NI（Super-NaturalInstructions 测试集，119 个任务约 9K 样本，按真实回答长度分为 [0,5]、[6,10]、[11,+∞] 三个子集，正文用长回答子集）；UnNI（随机采样 1 万样本）。

### 3.2 主要结果

在五个指令遵循数据集上，以 Rouge-L、GPT-4 反馈和人工评判衡量，MiniLLM 一致优于标准 KD 基线（SFT、SeqKD、监督式 KD），并从 120M 到 13B 良好扩展（图 1）。GPT-4 反馈显示：MiniLLM 生成的回答更精确、整体质量更高。

### 3.3 分析

进一步分析表明：MiniLLM 的暴露偏差更低、校准更好、长文本生成性能更高，且多样性损失可忽略。单步分解、教师混合采样与长度归一化三项策略分别对降低方差、抑制 reward hacking 和消除长度偏置有贡献。

## 结论

本文研究了把 LLM 知识蒸馏进小语言模型的问题。我们发现：最小化 forward KLD 的标准蒸馏方法在语言生成场景下并非最优——教师的输出分布比学生的包含更多模态，forward KLD 迫使学生分布高估教师分布的低概率区域。因此，我们提出最小化师生分布之间 reverse KLD 的 MiniLLM，并设计了优化该目标的算法。大量实验表明，MiniLLM 生成的回答更精确、整体质量高于标准 KD 模型。我们还发现 MiniLLM 具有更低的暴露偏差、更好的校准和更高的长文本生成性能，且保持良好的生成多样性。

## 参考文献

原文参考文献列表保持原文，见 `72-MiniLLM-论文原文.md` 末尾。
