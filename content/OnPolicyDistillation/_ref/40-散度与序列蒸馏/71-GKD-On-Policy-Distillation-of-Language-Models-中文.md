# GKD 论文全文中译

> 原文：On-policy Distillation of Language Models: Learning from Self-Generated Mistakes
> Agarwal, Vieillard, Zhou, Stanczyk, Ramos, Geist, Bachem 等（Google DeepMind），arXiv:2306.13649，ICLR 2024
> 中文全译，公式与数字保持原文。

## 摘要

知识蒸馏（KD）被广泛用于压缩教师模型以降低推理成本与显存占用——通过训练更小的学生模型实现。然而，当前面向自回归序列模型的 KD 方法存在分布不匹配问题：训练时看到的输出序列与学生在推理时生成的序列不一致。为解决这一问题，我们提出 Generalized Knowledge Distillation（GKD，广义知识蒸馏）。GKD 不再只依赖固定的输出序列集，而是在学生自己生成的输出序列上训练学生，并利用教师在这些序列上的反馈。与监督式 KD 方法不同，GKD 还允许灵活选择学生与教师之间的替代损失函数——当学生缺乏模仿教师分布的表达能力时，这可能有用。此外，GKD 使蒸馏与语言模型的 RL 微调能够无缝结合。我们在摘要、翻译和推理任务上展示了 GKD 用于任务特定蒸馏的效果，以及用于指令调优的任务无关蒸馏效果。

## 1 引言

自回归序列模型（如语言模型）在众多任务上展现了惊人能力，其成功的关键往往是训练数据量与模型参数量的扩展（Kaplan et al., 2020）。然而，参数量的扩展有代价：这类模型的部署受推理成本或显存占用限制。因此，实用大模型的一个关键目标是在尽量保留性能的前提下压缩模型、减少参数量。最主流的压缩技术之一是知识蒸馏（Hinton et al., 2015）：训练一个模型（学生）去复制另一个模型（教师）在特定任务集上的知识。通常学生参数少于教师，因此蒸馏能在保持比教师更低的推理成本与显存占用的同时提升任务表现。

当前面向自回归序列模型的蒸馏方法，要么需要从教师模型生成固定的输出序列集（Kim & Rush, 2016）——成本可能很高，要么使用固定的序列数据集、由教师以逐 token 概率标注（Sanh et al., 2019）。然而，使用固定数据集会导致分布不匹配：训练时看到的输出序列与学生在推理时自回归生成的序列不一致。这是模仿学习中的已知问题（Pomerleau, 1991; Ross & Bagnell, 2010）。此外，蒸馏的常见目标是最小化教师与学生分布之间的 forward KL。但学生可能没有足够表达能力来拟合教师分布，这会导致学生生成教师不太可能生成的样本（见图 A.16）。

本文提出 Generalized KD（GKD）来缓解上述问题。首先，我们认识到：自回归序列模型的 KD 可以看作一个与交互式专家有关的模仿学习问题（Ross et al., 2011）。基于这一洞察，GKD 在学生自己生成的 on-policy 序列上训练学生，而不是固定输出序列集，并以教师在这些序列上的概率作为专家标签。近期在语言模型自身输出序列上微调的成功（Ouyang et al., 2022; Singh et al., 2023）进一步支持了我们的想法。此外，GKD 允许优化替代的散度度量（如 reverse KL 与广义 JSD，见第 2 节），从而利用学生有限的容量专注于生成教师分布下更可能的样本。GKD 统一了若干现有的自回归语言模型 KD 方法，同时实例化出显著优于主流方法的新 on-policy 方法。

从不同规模 T5 学生模型的平均结果看，on-policy GKD 相对初始学生的提升幅度，相比基线 KD 方法的提升幅度，在摘要上为 2.1 倍、机器翻译上为 1.7 倍、算术推理上为 1.9 倍（图 1）。此外，GKD 在任务无关蒸馏上同样有效：在留出的 BBH 和 MMLU 基准上分别取得 2% 和 1% 的绝对准确率提升（图 10）。

我们的主要贡献：

- 针对自回归语言模型训练与推理的不一致，提出 GKD：利用 on-policy 的学生生成输出进行蒸馏，由教师在这些输出上的逐 token 概率引导。GKD 在任务特定（图 1）与任务无关 KD（图 10）上都显著优于常用方法。
- 展示 on-policy GKD 能与 RL 微调（如 RLAIF）无缝结合，这一组合此前未被探索（图 5）。
- 通过系统评估 GKD 的设计选择，给出实践洞察：蒸馏时使用学生生成的 on-policy 输出序列很重要；师生之间的最优散度因任务而异。

## 2 预备知识

### 自回归生成序列模型

记输入与输出序列分别为 $x, y$。设 $\mathbb V$ 为包含 $M$ 个 token 的词表，$y_{<n+1}=(y_1,y_2,\dots,y_n)$ 表示生成到第 $n$ 个 token 的输出序列，$L_y$ 为序列 $y$ 的长度。逐 token 的自回归策略 $p(\cdot|y_{<n},x)\in(0,1)^M$ 在输入 $x$ 与已生成序列 $y_{<n}$ 的条件下，输出词表中所有 token 的下一 token 概率分布。$y\sim p(\cdot|x)$ 表示给定输入 $x$ 采样输出序列 $y$。为简化记号，定义 $p(y_n|x):=p(y_n|y_{<n},x)$。

自回归生成基于此前生成的 token 逐个预测下一 token。预测第 $n$ 个 token $y_n$ 的概率 $p(y_n|x)$ 由温度为 $\gamma$ 的 softmax 决定：

$$
p(y_n|x)=\frac{\exp(z_n/\gamma)}{\sum_{i=1}^{M}\exp(z_i/\gamma)},
$$

其中 $z_n$ 是 token $y_n$ 的 logit 分数。$\gamma$ 越大随机性越强；越小则输出越确定，偏向最可能的词。训练时学生温度保持为 1；评测时用贪心采样（$\gamma\to0$）或温度采样（$\gamma>0$）。

### 基于 KL 的散度

两个概率分布之间的散度是分布相似性的度量，KL 散度是常用的度量。两个离散分布 $P(\mathcal C)$ 与 $Q(\mathcal C)$ 之间的 KL 散度为

$$
\mathcal D_{KL}(P\|Q)=\sum_{c\in\mathcal C}P(c)\log\frac{P(c)}{Q(c)}.
$$

KL 散度不对称：$\mathcal D_{KL}(P\|Q)\neq\mathcal D_{KL}(Q\|P)$。我们称 $\mathcal D_{KL}(P\|Q)$ 为 forward KL，$\mathcal D_{KL}(Q\|P)$ 为 reverse KL。在经验数据分布上的 forward KL 对应最大似然，即监督学习中优化的目标。在模型容量不匹配时，用 $Q_\theta(\mathcal C)$ 近似 $P(\mathcal C)$，最小化 reverse KL 与 forward KL 分别产生 mode-seeking（寻模态）与 mean-seeking（求均值）行为（图 A.16）。

KL 散度可以无界，而广义 JSD（Jensen–Shannon 散度）即使在支撑集不相交时也有界。JSD($\beta$) 用有界系数 $0<\beta<1$ 在 forward 与 reverse KL 之间插值：

$$
\mathcal D_{JSD(\beta)}(P\|Q)=\beta\mathcal D_{KL}\Big(P\Big\|\beta P+(1-\beta)Q\Big)+(1-\beta)\mathcal D_{KL}\Big(Q\Big\|\beta P+(1-\beta)Q\Big). \tag{1}
$$

Huszár (2015) 证明 $\lim_{\beta\to0}\mathcal D_{JSD(\beta)}(P\|Q)/\beta=\mathcal D_{KL}(P\|Q)$。因此，当 $\beta$ 接近 0 和 1 时，JSD($\beta$) 的梯度分别近似 forward KL 与 reverse KL。

## 3 自回归序列模型的蒸馏

### 问题设定

给定两个容量不同的自回归序列模型，$p_S$ 与 $p_T$ 分别表示学生与教师。假设学生有可学习参数 $\theta$，且 $p_S^\theta$ 对 $\theta$ 可微。另给定输入数据集 $X$。可选地，也可以有输入-输出序列对数据集 $(X,Y)$；若没有，可以从教师采样生成。对散度 $\mathcal D$，定义教师与学生逐 token 分布的差异为

$$
\mathcal D\big(p_T\|p_S^\theta\big)(y|x):=\frac{1}{L_y}\sum_{n=1}^{L_y}\mathcal D\big(p_T(\cdot|y_{<n},x)\|p_S^\theta(\cdot|y_{<n},x)\big), \tag{2}
$$

其中 $x$ 为输入，$y$ 为输出序列。例如，在式 (2) 中用 JSD($\beta$) 作为 $\mathcal D$，得到逐位置 JSD 的序列平均。

**监督微调（SFT）**。若只有固定的真实输出序列数据集、且不能查询教师策略，简单做法是最小化这些序列在学生策略下的负对数似然：

$$
L_{SFT}(\theta)=\mathbb E_{(x,y)\sim(X,Y)}\big[-\log p_S^\theta(y|x)\big].
$$

**序列级 KD（SeqKD, Kim & Rush, 2016）**。SeqKD 最大化教师生成的高概率序列的似然，可看作在教师生成输出上的监督微调。

**监督式 KD（Hinton et al., 2015; Sanh et al., 2019）**。学生被训练去模仿教师的逐 token 概率分布。学生 $p_S$ 用监督目标 $L_{SD}$ 对教师的目标逐 token 概率 $p_T$ 训练：

$$
L_{SD}(\theta):=\mathbb E_{(x,y)\sim(X,Y)}\Big[\mathcal D_{KL}\big(p_T\|p_S^\theta\big)(y|x)\Big], \tag{3}
$$

期望取自数据集样本。这一监督目标利用教师的完整逐 token 分布，提供丰富的训练信号。

### 3.1 广义知识蒸馏（GKD）

如上所述，常用 KD 方法使用固定的输出序列数据集（真实目标或教师生成）。然而，用这类方法蒸馏自回归学生模型会导致训练-推理分布不匹配：推理时学生自回归生成中遇到的部分序列，可能与训练时见到的相当不同。由于自回归模型任何一步的预测都依赖此前各步，这种不匹配会产生级联效应——早期的预测错误会影响后续预测，导致文本生成质量差。

为解决这一不匹配，我们大量借鉴模仿学习（IL）。特别是 on-policy 模仿方法（如 Ross et al., 2011）迭代地：用学生策略收集序列，取得这些序列的专家标签，然后在该数据集上重训学生。尽管 on-policy 方法在机器人与深度 RL 中很流行（Parisotto et al., 2015; Kelly et al., 2019; Agarwal et al., 2022），它们通常不被用于蒸馏自回归模型。我们把 on-policy 模仿扩展到蒸馏，提出 **on-policy KD**。

在蒸馏中使用 on-policy 数据时，学生能从教师 logits 获得关于其自生成输出序列中错误 token 的逐 token 反馈。这形成类似 RL 的反馈回路，有助于最小化训练-推理分布不匹配。而且随着学生在训练中演化，它生成的数据质量也在提高。

给定输入 $x$，学生生成输出序列 $y$，并在中间状态 $y_{<n}$ 上模仿教师的逐 token 分布 $p_T(y_n|x)$。具体地，on-policy 损失 $\mathcal L_{OD}$ 为

$$
L_{OD}(\theta):=\mathbb E_{x\sim X}\Big[\mathbb E_{y\sim p_S(\cdot|x)}\big[\mathcal D_{KL}\big(p_T\|p_S^\theta\big)(y|x)\big]\Big], \tag{4}
$$

其中不对学生的采样分布 $p_S(\cdot|x)$ 反向传播（与 on-policy 模仿一致）。不对采样过程反传使训练稳定且计算高效。在 on-policy KD 中，训练在学生很可能生成的输出序列上进行。训练时用温度 $\gamma=1$ 以鼓励学生生成序列的多样性。此外，给定无标注输入 prompt，用学生生成序列比用教师更便宜（因为模型规模不同）。

在 on-policy KD 基础上进一步统一监督与 on-policy 方法，我们提出更一般的方法——Generalized KD（GKD）。在 GKD 中，既可以选要优化的散度，也可以选用于训练的输出序列。具体地，可以优化教师与学生逐 token 概率分布之间的任意散度。对输出序列，GKD 使用固定数据集（教师生成或真实标注）与 on-policy 学生生成序列的混合。抽象地，GKD 最小化如下目标：

$$
L_{\mathrm{GKD}}(\theta):=(1-\lambda)\mathbb E_{(x,y)\sim(X,Y)}\big[\mathcal D(p_T\|p_S^\theta)(y|x)\big]+\lambda\mathbb E_{x\sim X}\Big[\mathbb E_{y\sim p_S(\cdot|x)}\big[\mathcal D(p_T\|p_S^\theta)(y|x)\big]\Big],
$$

其中 $\mathcal D(p_T,p_S)(y|x)$ 是教师与学生分布之间的散度（式 (2)），$\lambda\in[0,1]$ 是控制学生数据比例（即 on-policy 学生生成输出的占比）的超参数。与 on-policy KD 相同，不对学生采样过程反传梯度。

On-policy KD 与监督式 KD 分别是 GKD 在「散度取 forward KL、学生数据比例 $\lambda$ 取 1 和 0」时的实例。GKD 也允许 $\lambda$ 与散度的其他选择，本文对此进行探索。

**说明。** 与随机初始化的学生不同，我们假设能访问一个可以生成质量尚可的序列、教师能据此给出反馈的学生。实验中我们从经过监督微调的学生模型出发。这类似于广泛用于语言模型的两阶段 RLHF 训练：先 SFT，再在线 RL 微调。因此 GKD 可以借鉴 RLHF 的超参调优经验，并能以很小的算力开销、无额外超参数地与 RLHF 结合。

**GKD 中散度的选择。** 虽然 forward KL 是蒸馏的常用选择，它要求学生覆盖教师逐 token 分布 $p_T(\cdot|y_{<n},x)$ 的整个支撑集。这样做会让学生把概率质量分配给在 $p_T$ 下概率很低的 token $v$，从而导致幻觉与低质量生成。当学生模型容量远低于教师时，这一问题在温度采样下更容易发生（见图 A.16）。替代地，mode-seeking 散度（如 reverse KL）优先处理教师赋予高概率的 token，可以避免低质量生成，但代价是对给定输入的生成多样性下降。我们的实验表明：最优散度因任务而异。因此，选择 GKD 散度时需要考虑特定任务的多样性与性能权衡（见图 4、图 10）。

### 3.2 RL 微调 + On-policy GKD

在某些任务上，从教师模型蒸馏可能只是主目标的代理，而主目标可能不可微。我们可以用强化学习（RL）直接优化它。方便的是，on-policy GKD 很容易与来自人类（RLHF）或 AI 反馈（RLAIF）的 RL 微调结合，因为它只需要学生的输出样本。具体来说，若想在保持接近教师策略的同时优化学生策略的标量奖励 $r$，得到如下正则化 RL 微调目标：

$$
\mathbb E_{x\sim X}\Big[(1-\alpha)\underbrace{\mathbb E_{y\sim p_S^\theta(\cdot|x)}\left[r(y)\right]}_{\text{RL 目标}}-\alpha\underbrace{\mathbb E_{y\sim p_S(\cdot|x)}\big[\mathcal D(p_T\|p_S^\theta)(y|x)\big]}_{\text{广义 on-policy 蒸馏}}\Big], \tag{5}
$$

其中 $\alpha\in[0,1]$ 控制蒸馏损失相对 RL 目标的强度。$\alpha=1$ 时只做蒸馏。该目标允许在最大化奖励的同时通过蒸馏改进模型的其他能力，可能减少「对齐税」——用语言模型对齐人类偏好时通用能力的下降（Ouyang et al., 2022）。我们把这一想法用于 RLAIF 缓解幻觉，同时通过蒸馏提升下游性能（图 5）。

**说明。** 在 RLHF 或 RLAIF 中，通常用 reverse KL 约束学到的策略保持接近初始策略。若只想对现有 RL 微调流程做小幅修改，建议在把 GKD 与 RL 结合时使用 reverse KL 或 JSD(0.9)。

## 4 实验

我们在摘要生成、机器翻译与算术推理三类语言生成任务上评估 GKD 蒸馏语言模型的效果。学生为不同规模的监督微调 T5 模型（T5-small 到 T5-XL），教师为监督微调的 T5-XL（约 3B 参数）。比较基线包括监督微调、SeqKD 与监督式 KD。

**任务特定蒸馏。** 相对初始学生的提升幅度，on-policy GKD 相比基线 KD 方法的提升幅度，在摘要（XSum）、翻译（WMT）与算术推理（GSM8K）上分别为 2.1 倍、1.7 倍、1.9 倍（图 1）。评测时 XSum 与 GSM8K 用贪心采样，WMT 用 beam search。GKD 中使用 JSD(0.1)（WMT）与 forward KL（其他任务）。

**与 RL 微调结合。** 在 RLAIF 任务上，GKD + RL 的组合在减少幻觉的同时提升下游表现（图 5）。

**任务无关蒸馏。** 在指令调优设置中，GKD 在留出的 BBH 与 MMLU 基准上分别取得 2% 与 1% 的绝对准确率提升（图 10）。

**设计选择。** 系统评估表明：蒸馏时使用学生生成的 on-policy 输出序列至关重要；师生之间的最优散度因任务而异（forward KL、reverse KL、JSD($\beta$) 各有适用场景）。

## 结论

本文提出 GKD 以解决自回归语言模型蒸馏时的训练-推理分布不匹配问题。GKD 在三个语言生成任务——摘要生成、机器翻译与算术推理——上一致优于常用知识蒸馏方法。我们还展示了 GKD 能与强化学习结合，在蒸馏大教师模型知识的同时优化序列级奖励；我们相信这能改进广泛使用的语言模型 RLHF 训练阶段。未来工作的一个有趣方向是把 GKD 扩展到音频（Radford et al., 2023）、视频（Villegas et al., 2022）与文本到图像生成（Yu et al., 2022）等自回归序列模型。我们希望本文对致力于提升生成式自回归序列模型性能与效率的研究者和从业者有所价值。

## 参考文献

原文参考文献列表保持原文，见 `71-GKD-On-Policy-Distillation-of-Language-Models.md` 末尾。
