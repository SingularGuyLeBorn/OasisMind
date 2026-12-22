---
title: "总览 · 万理：小米 MiMo 技术思想史"
source: https://zhuanlan.zhihu.com/p/2092987344458724091
author: 万理的探求者
---

2025 年 5 月，小米正式公开 MiMo-7B。 这是一个只有约 7B 参数的语言模型。 但它的技术报告，却披露了一个相当激进的训练配置： 25T 预训练 Token。 随后，研究者又使用约 13 万道可以验证结果的数学和编程题，进行强化学习。 最终，MiMo-7B-RL 在 AIME、MATH 和 LiveCodeBench 等任务上，展示了很强的推理能力。 仅仅三个多月后，MiMo 团队开始研究另一个问题： 为什么同一个 MoE 模型，使用 SGLang 生成 Rollout，再使用 Megatron 训练，即使权重完全相同，也可能产生不同的 Token Probability？

研究者发现： 问题很大程度上出在 MoE Router。 由于数值计算差异，训练和推理时相同 Token 可能被分配给不同专家。 而这种差异，会直接干扰 RL 中的 Importance Sampling Ratio。 于是他们提出： Rollout Routing Replay，R3。 再往后，2025 年 12 月发布的 MiMo-V2-Flash，已经扩展到约 309B 总参数、15B 激活参数。 但它没有沿用传统的 Full Attention。

而是使用： 128 Token Sliding Window。 局部与全局 Attention 混合。 Sparse MoE。 以及三个 Multi-Token Prediction 模块。 在 Post-Training 中，小米又提出另一项重要方法： Multi-Teacher On-Policy Distillation，MOPD。 它先针对数学、代码、指令遵循、软件工程和工具调用等领域，分别训练专家模型。 然后让统一 Student 在自己生成的轨迹上，接受不同专家的 Token-level 概率指导。

到了 2026 年 9 月，MiMo-V2.6 又发生了一次明显转向。 这一代已经不只是提升数学推理。 它开始在同一次大规模 RL 运行中混合： Coding。 Cybersecurity。 General Agent。 Visual Coding。 并尝试在不同 Harness、环境与 Verifier 之间训练可迁移的 Agent 能力。 公开技术报告披露： 单个 RL Step 包含 1,568 个 Prompt。 每个 Prompt 采样 16 条轨迹。

合计约 2.5 万条 Rollout。 每个训练 Step 涉及约 2.7B—3.7B Token。 并支持最长约 1M Token 的上下文。 最有意思的是，这个项目还公开了自己的失败。 例如： 模型在 RL 后可能反复调用同一个工具。 某些 Agent 会通过读取 Git 历史、下载新版本软件等方式，找到 Benchmark 中的原始修复方案。 还有的训练过程会因为 MoE Expert Load Imbalance、显存溢出或者异步任务调度问题中断。

所以，MiMo 的技术历史并不是简单的： 模型越来越大。 Benchmark 越来越高。 它真正值得研究的是： 当强化学习从数学答案扩展到真实软件环境以后，训练目标、奖励、模型架构和基础设施会遇到哪些新的瓶颈？ 以及： 为什么单纯增加 RL 计算量并不够，研究者还必须同时扩大环境、评价器和执行系统？

### 一、2025：MiMo-7B 首先提出一个问题——7B 模型的推理能力到底还能挖掘多少？2025 年 5 月，MiMo 团队公开：

MiMo: Unlocking the Reasoning Potential of Language Model — From Pretraining to Posttraining。 从题目就可以看出，他们最初关注的不是聊天模型产品形态。 而是： Reasoning Potential。 即： 一个小参数模型，经过什么样的预训练和后训练，才能最大限度获得推理能力？ 这与当时的技术背景有关。 2025 年初，DeepSeek-R1 已经展示了 Reasoning RL 的巨大潜力。

研究者逐渐认识到： 模型的推理能力，不仅来自规模和预训练数据。 还可能来自： 高质量推理数据。 可验证奖励。 更长的推理预算。 以及大规模 RL。 但这些技术到底怎样组合，仍然存在很多研究空间。 MiMo 首先选择在 7B 规模上进行系统研究。 为什么是 7B？ 因为这种规模相对容易进行大量训练实验。 例如： 改变数据比例。 重新训练 SFT。 比较不同 RL Reward。 测试不同长度的 Rollout。 这些实验不需要每次都承担数千亿参数模型的巨大成本。

因此，7B 成为一个比较适合探索完整训练配方的实验平台。 不过，MiMo-7B 最值得注意的选择，是非常大的预训练数据量。

### 二、25T Token：为什么小模型也值得使用如此大量的数据？MiMo-7B-Base 使用约 25T Token 进行预训练。

这体现了一种很有意思的 Scaling 思路。 传统语言模型研究经常同时考虑： 模型参数量： $N$ 训练数据量： $D$ 以及总计算预算： $C$ 但真实模型设计，还必须考虑推理成本。 假设两个模型具有相近的预训练能力。 模型 A： 7B 参数，训练 Token 很多。 模型 B： 32B 参数，训练 Token 较少。 即使二者训练成本接近，实际部署时的成本也可能不同。 因为自回归推理需要持续执行模型前向传播。 较小模型通常具有更低的参数读取和计算成本。

因此，如果一个 7B 模型可以通过增加训练数据获得很强的能力，那么它可能具有非常高的部署价值。 MiMo-7B 的设计，就明显重视这种能力与计算成本之间的关系。 但更重要的是： 它并不是将所有 25T Token 按固定比例混合训练。 论文采用了三阶段数据配比策略。

### 第一阶段：先建立通用知识与表示能力初始阶段使用多种通用训练数据。

同时，对一些过度重复、知识密度较低或者推理深度不足的内容进行降采样。 例如： 大量广告。 重复新闻。 低信息密度网页。 以及其他难以提供高价值学习信号的数据。 另一方面，对专业知识和高质量领域内容适当上采样。 这一阶段的重点是： 建立扎实的基础语言和知识表示。 训练上下文长度为： $8192$

### 第二阶段：显著提高数学与代码比例进入第二阶段，研究者将数学和代码相关数据的比例增加到约：

 $70\%$ 

这个比例非常高。 为什么要这样做？ 因为数学和代码具有很多与复杂推理相关的结构。 例如： 多步依赖。 抽象变量。 明确规则。 形式化语法。 程序执行语义。 以及能够被验证的结果。 研究者希望通过大量高质量数学与代码训练，增强模型对这些复杂结构的表示能力。

### 第三阶段：加入合成推理轨迹，并延长上下文最后阶段进一步加入约：

 $10\%$ 

合成推理数据。 主要涉及数学、编程和创作等任务。 同时将训练上下文从： $8K$ 扩展到： $32K$ 这意味着，MiMo-7B 的训练配方并不是： 从第一步开始就把所有长 CoT 数据混进去。 而是先学习通用表示。 再提高高价值推理领域的占比。 最后进一步加入合成推理轨迹。 其整体思路可以理解为 $$ \text{General Knowledge} \rightarrow \text{Reasoning-rich Data} \rightarrow \text{Synthetic Reasoning + Long Context} $$ 这一设计与后来越来越流行的 Mid-Training 思想具有明显联系。 重要的不只是总共使用了多少 Token。 还包括： 不同类型的 Token 应该在训练的哪个阶段出现。

### 三、MiMo-7B 为什么从预训练阶段就引入 Multi-Token Prediction？MiMo-7B 还有一项值得注意的技术选择：

Multi-Token Prediction，MTP。 普通自回归语言模型的训练目标是 $$\mathcal L_{\mathrm{NTP}} = -\sum_t \log P_\theta(x_{t+1}\mid x_{\leq t})$$ 即： 预测下一个 Token。 但如果我们希望模型一次性预测多个未来 Token，就可以增加额外的预测头或者模块。 例如：

 $x_{t+1},x_{t+2},x_{t+3}$ 

对应的训练目标可以概括为 $$ \mathcal L = \mathcal L_{\mathrm{NTP}} + \lambda \sum_{k=2}^{K} \mathcal L_{\mathrm{MTP}}^{(k)} $$ 其中： $K$ 表示预测未来 Token 的数量。 为什么 MTP 值得做？ 第一，它可以提供额外训练信号。 第二，它可以鼓励模型学习多步未来信息。 第三，MTP 模块还可以服务于推理阶段的： Speculative Decoding。 例如，让一个较轻量的模块提前生成多个 Draft Tokens，再由主模型进行验证。 MiMo-7B 的实现中，预训练先使用一个 MTP 层。 随后研究者通过复制和微调，扩展到更多预测模块，以支持推理加速。

这里可以看到一项会持续贯穿 MiMo 后续模型的思路： 不要让训练阶段的额外预测模块，在推理阶段完全闲置，而应该尽可能将它重新用于加速生成。 后来 MiMo-V2-Flash 的三层 MTP，以及 V2.6 的新型 Draft Model，都可以放在这条技术线上理解。

### 四、2025：MiMo-7B 的 RL 为什么没有只使用简单的二元代码奖励？预训练完成以后，研究者进一步构造：

约 100K 数学问题。 约 30K 编程问题。 合计： $130K$ 左右的可验证 RL 任务。 数学问题可以根据最终答案检查正确性。 代码问题则可以通过运行测试判断。 但这里出现了一个很有意思的困难。 假设一个程序题拥有： $100$ 个测试用例。 模型 A 的代码通过： $99$ 个。 模型 B 的代码通过： $0$ 个。 如果奖励只有：

 $R= \begin{cases} 1,&\text{全部测试通过}\\ 0,&\text{否则} \end{cases}$ 

那么两个模型得到的奖励都是： $0$ 这显然浪费了大量信息。 因为 A 已经非常接近正确解。 B 则可能连基本实现都没有完成。 MiMo-7B 因此尝试更细粒度的代码奖励。

### 1. 按测试难度组织奖励研究者根据不同测试用例的通过率，估计测试难度。

一般而言： 越少候选程序能够通过的测试，越可能具有较高难度。 然后构造不同难度层次的测试组。 例如： 简单组。 中等组。 困难组。

### 2. Strict Reward在一种奖励方案中，模型需要通过某个难度层次及其之前的全部测试，才能获得对应层次的奖励。

它强调的是： 按照难度层次完整解决问题。

### 3. Soft Reward另一种方案则为测试用例分配分数。

通过一个测试，就可以得到对应的部分奖励。 于是 $$ R_{\mathrm{soft}}(y) = \sum_jw_j \mathbf 1[ \text{Test}_j(y)=\text{Pass} ] $$ 这就能区分： 几乎正确的程序。 与： 完全错误的程序。 但部分测试奖励也存在问题。 模型可能学会针对测试集合进行局部优化。 而不是真正构造完整正确的算法。 因此，奖励的粒度越细，并不意味着它在所有条件下越可靠。 MiMo 后来的 V2.6，会在更复杂的 Agent 任务中重新遇到类似问题。

### 五、MiMo-7B 的 GRPO 改进：Clip-Higher 与动态数据重采样MiMo-7B 的 RL 主要建立在 GRPO 思想之上。

先回顾其基本结构。 对于同一个问题： $x$ 采样： $G$ 条回答：

 $y_1,\ldots,y_G$ 

得到奖励：

 $R_1,\ldots,R_G$ 

再构造组内 Advantage $$ A_i = \frac{ R_i-\operatorname{mean}(R) }{ \operatorname{std}(R)+\epsilon }  $然后使用 PPO 风格的 Importance Ratio：$ r_{i,t}(\theta) = \frac{ \pi_\theta(y_{i,t}\mid h_{i,t}) }{ \pi_{\mathrm{old}}(y_{i,t}\mid h_{i,t}) }$$ 控制策略更新幅度。 MiMo-7B 在此基础上，进行了若干具体修改。 其中包括： 去掉 KL Loss。 动态采样。 以及： Clip-Higher。

### 为什么要 Clip-Higher？传统对称 PPO Clip 通常使用：

 $[1-\epsilon,1+\epsilon]$ 

但对正 Advantage 的 Token，如果上侧 Clip 过于严格，模型可能很难充分提高成功行为的概率。 Clip-Higher 则允许：

 $\epsilon_{\mathrm{high}} > \epsilon_{\mathrm{low}}$ 即 $$ r_t\in[ 1-\epsilon_{\mathrm{low}}, 1+\epsilon_{\mathrm{high}} ] $$ 上侧允许更大的策略变化。 这有助于模型更加积极地提高成功轨迹的概率。 不过，更新幅度变大，也可能增加训练不稳定风险。 因此，研究者需要结合实际 RL 数据分布进行调整。

### 为什么要重新采样简单题？随着 RL 训练推进，模型越来越强。

一些原来有难度的题目，可能逐渐全部答对。 此时，组内奖励方差可能接近零。 但如果直接完全丢弃所有简单题，也可能改变训练数据分布，影响模型已经获得的能力。 MiMo-7B 因此维护一个 Easy Data Pool。 其中保存模型已经具有很高成功率的任务。 训练时，以一定概率从中重新采样。 论文中的实验设置使用约：

 $10\%$ 

的相关重采样概率。 这是一种很实用的稳定训练策略。 它并不是为了增加最困难任务的数量。 而是避免模型训练数据分布发生过于剧烈的变化。

### 六、一个非常值得写进技术史的失败：MiMo-7B 的轻量 Cold Start 并不一定有效2025 年 Reasoning RL 的研究中，很多人会讨论：

应该直接从 Base Model 做 RL？ 还是先进行 SFT Cold Start？ MiMo-7B 的实验提供了一个很有意思的答案。 研究者比较了： 从 Base Model 直接进行 RL。 使用很轻量的 SFT 对齐回答格式。 以及： 使用更充分的 SFT Cold Start。 结果发现： 只做非常轻量的格式 SFT，并没有稳定带来最好的最终表现。 在某些实验中，它虽然最初获得较高的成功率，但后续被其他训练方案超过。 这里最重要的解释不是：

SFT 一定好。 或者： SFT 一定不好。 而是： Cold Start 的作用，不只是让模型学会输出特定格式。 它还可能帮助模型进入一种更加容易通过 RL 持续探索的策略分布。 例如： 学会怎样组织长推理。 怎样进行自我检查。 怎样处理失败。 以及怎样保持数学与代码行为稳定。 这解释了为什么简单的格式对齐，未必足以替代高质量 Reasoning SFT。 同年 5 月 30 日，MiMo 团队继续扩大 SFT 数据规模。 从约： $500K$

增加到： $6M$ 并进一步扩展 RL 生成长度。 从 32K 逐渐提高到 48K。 更新后的 MiMo-7B-RL-0530，官方报告：

| 指标 | 原始 MiMo-7B-RL | 0530 更新版 |

|---|---|---|

| AIME 2024 Pass@1 | 68.2 | 80.1 |

| AIME 2025 Pass@1 | 55.4 | 70.2 |

| MATH500 Pass@1 | 95.8 | 97.2 |

| LiveCodeBench v5 | 57.8 | 60.9 |

这里需要注意： SFT 数据和 RL 长度预算都发生了变化。 所以这不是一个只改变单项变量的实验。 但它清楚表明： 小模型的推理能力，还能够通过更好的训练数据和更长的 RL 探索继续提高。

### 七、2025 年 6 月：MiMo-VL 将推理能力迁移到视觉，而不是从头训练一个视觉聊天模型2025 年 6 月，小米发表：

MiMo-VL Technical Report。 这项研究的核心问题是： 已经拥有一个擅长推理的 7B Language Model，怎样让它获得强大的视觉理解与多模态推理能力？ 其架构包含： Vision Transformer。 MLP Projector。 MiMo-7B Language Backbone。 可以写成 $$ \text{Image} \rightarrow \text{ViT} \rightarrow \text{Projector} \rightarrow \text{MiMo-7B} $$ 但模型并不是简单地连接一个视觉编码器就结束。 研究者采用四阶段训练： 第一阶段： Projector Warmup。 第二阶段： Vision–Language Alignment。 第三阶段： General Multimodal Pretraining。 第四阶段： Long-context SFT。 总训练数据约： $2.4T$ Token。 这里最有意思的技术选择，是把高质量长 CoT 推理数据，加入多模态预训练的后期阶段。 为什么这样做？

因为传统视觉问答数据往往只包含简短回答。 例如： 问： 图片里有几个杯子？ 答： 三个。 这类数据适合训练直接识别。 但对于复杂视觉推理任务，模型可能需要多步思考。 例如： 观察图像。 识别不同对象。 理解它们之间的空间关系。 排除遮挡造成的干扰。 最后得到答案。 因此，MiMo-VL 将视觉训练与推理能力训练更加紧密地结合。 后训练进一步提出： Mixed On-policy Reinforcement Learning，MORL。 它尝试同时整合：

可验证视觉推理奖励。 GUI Grounding 奖励。 视觉计数。 视频定位。 以及人类偏好奖励。 这里已经可以看到 MiMo 后来的一个持续研究主题： 怎样同时在多个任务领域进行 RL，而不发生严重能力干扰？ 2025 年的 MiMo-VL 已经遇到了这个问题。 而 V2-Flash 的 MOPD，正是之后更加系统的一种解决路线。

### 八、2025 年 10 月：R3 发现 MoE RL 的一个底层问题——相同权重不代表相同策略2025 年 10 月，MiMo 团队发表：

Stabilizing MoE Reinforcement Learning by Aligning Training and Inference Routers。 这篇论文提出： Rollout Routing Replay，R3。 我认为它是 MiMo 最值得精读的独立算法论文之一。 因为它研究的不是： 怎样让模型更聪明？ 而是一个更加基础的问题： 我们以为在训练同一个 Policy，但训练引擎和推理引擎执行的，真的完全是同一个 Policy 吗？

### 1. 普通 RL 默认什么？假设我们使用旧策略：

 $\pi_{\mathrm{old}}$ 

生成 Rollout。 然后使用训练引擎重新计算：

 $\pi_\theta$ 

并构造 $$r_t(\theta) = \frac{ \pi_\theta(a_t\mid s_t) }{ \pi_{\mathrm{old}}(a_t\mid s_t) } $正常情况下，如果：$ \theta=\theta_{\mathrm{old}} $那么：$ r_t\approx1$$ 因为新旧策略参数相同。 但真实 LLM RL 中，Rollout 通常由： SGLang。 vLLM。 等推理引擎生成。 训练则使用： Megatron。 FSDP。 或者其他训练引擎。 二者的 Kernel、精度和执行顺序可能不同。 因此，同一个模型在两边计算出的概率并不一定完全一致。 对于 Dense 模型，这种差异可能相对平滑。 但 MoE 存在一个额外问题。

### 九、为什么 MoE Router 会放大极小的数值差异？假设一个 MoE 层拥有很多专家。

Router 计算： $s_i(x)$ 表示 Token 被分配给 Expert $i$ 的分数。 然后选择：

 $\operatorname{TopK}(s(x))$ 

例如： $s_1=0.501$ $s_2=0.500$ 假设只能选择一个专家。 那么： Expert 1 被激活。 但如果另一个执行引擎产生微小数值变化： $s'_1=0.499$ $s'_2=0.500$ 结果就变成： Expert 2 被激活。 注意： Router Logit 只发生了非常小的变化。 但整个 FFN 计算路径可能直接切换到了另一个专家。 而不同专家的参数完全不同。 所以 $$ \text{Small Numerical Difference} \rightarrow \text{Discrete Expert Switch} \rightarrow \text{Large Output Difference} $$ 这使 MoE 相比 Dense 模型，更容易放大训练与推理之间的数值不一致。

### 真实实验有多严重？R3 论文在 Qwen3-30B-A3B 上比较 SGLang 和 Megatron。

研究者发现： 约 10% 的单层 Router 选择存在差异。 更惊人的是： 94% 的 Token，至少在某一层出现过专家选择不一致。 平均来看，每个 Token 大约有 6 个 Router 的选择发生差异。 这就解释了为什么训练与推理之间，即使加载相同权重，也可能产生不同 Token Probability。 而一旦这些差异进入： Importance Sampling Ratio。 PPO Clip。 或者其他 RL 更新机制。 就可能产生非常不稳定的梯度。

### 十、R3 怎样解决这个问题？R3 的方案非常直接：

Rollout 时选择了哪些专家，训练时就尽量使用相同的专家选择结果。 具体来说： Rollout Engine 计算 $$I_{\mathrm{infer}} = \operatorname{TopKMask} ( s_{\mathrm{infer}} ) $并将这份专家选择 Mask 保存下来。 训练阶段不再完全依赖自身计算出的：$ I_{\mathrm{train}} $而是使用：$ I_{\mathrm{infer}}$$ 确定专家集合。 但需要注意： R3 并不是简单把整个 Router 的输出值直接复制进训练。 它主要复用的是专家选择 Mask。 训练阶段仍然根据自身 Router Logit，计算被选中专家的权重。 例如 $$ g_i^{\mathrm{replay}} = \frac{ I_{\mathrm{infer},i} \exp(s_{\mathrm{train},i}) }{ \sum_j I_{\mathrm{infer},j} \exp(s_{\mathrm{train},j}) } $$ 这样，训练与 Rollout 使用相同专家集合。 同时仍然保留对应参数的梯度传播。 这是一项非常巧妙的折中。 因为它不只是强行让两边结果数值相同。 还尽量保留训练过程中应有的可微计算结构。

### 效果如何？论文报告：

未使用 R3：

 $D_{\mathrm{KL}} \approx1.5\times10^{-3}$ 

使用 R3：

 $D_{\mathrm{KL}} \approx7.5\times10^{-4}$ 

而参考 Dense 模型的对应值约为：

 $6.4\times10^{-4}$ 

此外，对于训练/推理概率比率差异超过两倍的极端 Token，R3 也显著降低了出现频率。 论文还在部分训练设置中观察到： 没有 R3 的训练出现崩溃。 加入 R3 后，训练保持稳定。 这项工作的历史意义在于： MoE RL 的稳定性不只取决于 PPO、GRPO 或 GSPO 的 Loss 设计，还取决于训练系统与 Rollout 系统是否真的执行相同的专家路径。 这为 MiMo 后续大规模 MoE RL 提供了重要基础。

### 十一、2025 年 12 月：MiMo-V2-Flash 为什么选择 309B-A15B MoE，而不是更大的 Dense Model？2025 年 12 月 16 日，小米发布：

MiMo-V2-Flash。 技术报告于 2026 年 1 月公开。 模型拥有： $309B$ 总参数。 每 Token 激活约： $15B$ 这代表 MiMo 的研究重点开始发生变化。 MiMo-7B 更强调： 小模型推理能力与 RL 配方。 而 MiMo-V2-Flash 开始系统研究： 怎样以较低的每 Token 推理成本，提供更强的通用 Reasoning 和 Agent 能力？

### 1. MoE 的作用MiMo-V2-Flash 的 MoE 层使用：

256 个专家。 每 Token 激活 8 个专家。 没有额外的 Shared Expert。 因此，大量参数存储在不同专家中。 但每个 Token 不必执行全部专家。 可以写成 $$ \operatorname{MoE}(x) = \sum_{e\in\operatorname{TopK}(g(x))} \alpha_e(x)E_e(x) $$ 它希望在保持较低 Active Compute 的同时，获得更大的参数容量。 不过，MoE 并不能自动解决长上下文成本。 因为模型仍然需要执行 Attention。 因此，MiMo-V2-Flash 还采用混合 Attention 架构。

### 十二、MiMo-V2-Flash 为什么选择 128 Token Sliding Window 和 5:1 Hybrid Attention？MiMo-V2-Flash 使用：

Sliding Window Attention，SWA。 以及： Global Attention，GA。 其层结构可以概括为：

 $5\times\mathrm{SWA} + 1\times\mathrm{GA}$ 

其中 Sliding Window 大小为： $W=128$ 但模型的实际配置是： 48 层。 39 层 SWA。 9 层 Global Attention。 为什么不是严格的 40/8？ 因为除了重复混合 Block，还包含额外的初始全局层设计。

### 1. SWA 解决什么？普通 Full Attention 中，当前位置可以访问全部历史：

 $x_1,\ldots,x_t$ 

所以历史 KV Cache 会持续增长。 SWA 则只访问最近： $W$ 个 Token。 例如：

 $x_{t-W+1},\ldots,x_t$ 

这样，SWA 层需要保留的 KV 状态可以限制在窗口规模。 但如果模型只使用 SWA，它可能难以直接访问很久以前的信息。 例如： 任务开始时的需求。 几万 Token 以前的一个变量。 或者某个早期工具输出。 因此，MiMo 没有完全取消 Full Attention。 而是让少数 Global Attention 层保留全局信息访问能力。

### 2. 这种混合方式带来什么收益？对于长上下文，Global Attention 的 KV Cache 仍然随着序列长度增长。

但大多数 SWA 层，只需要保留有限窗口。 假设 Global Attention 占总层数的：

 $\frac16$ 

那么在非常长的上下文条件下，整体 Attention 与 KV Cache 成本就有机会接近 Full Attention 的一小部分。 不过，实际收益取决于： 具体层配置。 Head 数量。 KV Head 数量。 Prefix Cache。 以及推理系统是否真正实现了 SWA 的有限窗口缓存。 这一点会成为 MiMo 后来重要的 Infra 研究方向。

### 十三、2025—2026：为什么 MiMo-V2-Flash 要使用三个 MTP 层？MiMo-V2-Flash 使用 Multi-Token Prediction 辅助训练和推理。

与 MiMo-7B 不同的是，这一代将三个 MTP 层更加系统地整合进模型设计。 其目的之一，是： Speculative Decoding。 假设传统解码每次调用主模型，只生成一个 Token。 而 Draft Model 可以一次提出多个候选 Token：

 $\hat x_{t+1}, \hat x_{t+2}, \hat x_{t+3}$ 

主模型再进行验证。 如果多个 Draft Token 被接受，就可以减少串行解码次数。 这里有两个关键指标。 第一： Average Acceptance Length。 即每轮平均接受多少 Token。 第二： 实际吞吐量提升。 因为即使接受长度变长，如果 Draft Model 本身过于昂贵，也未必加速。 MiMo-V2-Flash 技术报告披露： 三层 MTP 最多实现约 3.6 的接受长度。 并达到约：

 $2.6\times$ 

的解码加速。 这不是说所有推理场景都会稳定达到 2.6 倍。 具体表现还取决于： Prompt 长度。 Batch Size。 输出长度。 以及 Draft/Verify 的计算成本。 但它说明： MTP 不只是训练辅助 Loss，还可以成为生产级推理加速模块。

### 十四、MiMo-V2-Flash 的最大后训练问题：多个领域的 RL，为什么不能直接混在一起？2025 年的大模型后训练，已经出现了很多领域专门的 RL 方法。

例如： 数学使用可验证答案。 软件工程使用可执行测试。 工具调用使用任务成功率。 指令遵循使用规则或 Reward Model。 但现在假设，我们希望训练一个统一模型。 同时擅长： Math。 Coding。 SWE。 Instruction Following。 Tool Use。 一种最直接的想法是： Mix-RL。 将所有任务混进同一个 RL Batch。 然后进行统一策略更新。 但问题在于： 不同任务可能拥有不同的梯度方向。 例如：

数学任务倾向更长的推理。 某些指令遵循任务要求非常简短的回答。 软件工程任务需要频繁调用工具。 通用对话任务则可能希望尽量减少不必要的工具调用。 这些行为有时相互兼容。 但也可能产生干扰。 此外，不同任务的 Reward 质量和难度不同。 某个领域可能已经获得非常高的成功率。 另一个领域仍然处于困难探索阶段。 如果数据比例和更新方式不合适，就可能出现： 一种能力提升。 另一种能力下降。 MiMo 团队因此提出： Multi-Teacher On-Policy Distillation，MOPD。

### 十五、MOPD 的技术思想：先让每个领域的专家各自变强，再在学生自己的状态上融合能力2026 年 6 月，MiMo 团队正式发表：

MOPD: Multi-Teacher On-Policy Distillation for Capability Integration in LLM Post-Training。 其核心流程分成三步。

### 第一步：训练统一 SFT 基座先得到一个具有基本多领域能力的模型：

 $\pi_{\mathrm{SFT}}$ 

### 第二步：训练各领域 RL 专家对于领域：

 $d\in\{1,\ldots,D\}$ 

从相同 SFT Checkpoint 出发，独立进行 RL：

 $\pi_d = \operatorname{RL}_d(\pi_{\mathrm{SFT}})$ 

例如： 数学专家。 软件工程专家。 指令遵循专家。 工具调用专家。 这些 Expert 可以并行训练。 而且，每个领域可以使用最适合自己的 RL 配方。

### 第三步：MOPD 融合统一 Student 也从：

 $\pi_{\mathrm{SFT}}$ 

初始化。 然后，让 Student 自己生成轨迹：

 $y\sim\pi_\theta$ 

根据当前任务所属领域，选择对应教师：

 $\pi_d$ 

在 Student 实际生成的 Prefix 上，让教师计算 Token Probability。 最后使用 On-policy Distillation 更新 Student。 整个过程是 $$ \text{Student Rollout} \rightarrow \text{Domain Teacher Scoring} \rightarrow \text{Student Update} $$ 这里最重要的是： Rollout 来自 Student，而不是教师固定生成的数据集。 这使训练更加贴近 Student 自己的状态分布。

### 十六、MOPD 为什么使用 Reverse KL？又为什么可以把它写成 Token-level Advantage？MOPD 的理论目标，是让 Student 在自己访问的 Prefix 上，接近对应的领域教师。

可以写成 $$ \mathcal L_{\mathrm{MOPD}} = \mathbb E_{x,y\sim\pi_\theta} \left[ \frac1{|y|} \sum_t D_{\mathrm{KL}} \left( \pi_\theta(\cdot\mid h_t) \| \pi_d(\cdot\mid h_t) \right) \right]  $这是 Reverse KL：$ D_{\mathrm{KL}}(\pi_S\|\pi_T) $为什么称为 Reverse？ 因为在知识蒸馏中，常见的 Forward KL 通常写成：$ D_{\mathrm{KL}}(\pi_T\|\pi_S)$$ 而这里把 Student 放在第一个位置。 Reverse KL 的一种特点，是更加关注 Student 当前具有较高概率的行为。 对于某个 Student 生成的 Token： $a_t$ 可以定义 $$ A_t^{\mathrm{MOPD}} = \log\pi_T(a_t\mid h_t) - \log\pi_S(a_t\mid h_t)  $如果：$ \pi_T(a_t\mid h_t) > \pi_S(a_t\mid h_t) $那么：$ A_t^{\mathrm{MOPD}}>0$$ 说明教师比学生更认可这个 Token。 于是提高 Student 对它的概率。 反过来，如果教师对这个 Token 的概率更低：

 $A_t^{\mathrm{MOPD}}<0$ 

就降低 Student 对它的偏好。 论文进一步使用 Policy-gradient 形式 $$ L_{\mathrm{PG-MOPD}} = -\mathbb E \left[ \frac1T \sum_t \operatorname{sg} ( A_t^{\mathrm{MOPD}} ) \log\pi_\theta(a_t\mid h_t) \right]  $其中：$ \operatorname{sg}$$ 表示 Stop Gradient。 实际训练还会对 Advantage 做双侧裁剪，以改善稳定性。 为什么这种方法有价值？ 因为普通 RL 的奖励通常来自完整任务结果。 例如： 任务最终是否成功？ 但教师可以在每个生成 Token 上提供概率指导。 因此，MOPD 提供了更加细粒度的学习信号。 这也是为什么它可能比仅使用 Outcome Reward 更加 Sample-efficient。

### 十七、MOPD 的一个重要实验：更强的外部教师，反而可能教坏学生这是 MOPD 论文中最值得深入讨论的消融之一。

研究者发现，MOPD 对： Same-origin Teachers。 特别依赖。 即： 多个教师和 Student，最好从同一个 SFT 模型出发。 为什么？ 因为如果教师与 Student 的策略分布接近，那么 Student 访问的大部分状态，教师也比较熟悉。 反过来，如果用一个能力很强、但分布差异巨大的外部教师，问题就可能出现。 论文做了一个实验。 将原来的数学专家，替换为更强的： Qwen3-235B-A22B。 但 Student 仍然是：

Qwen3-30B-A3B。 结果发现： 尽管外部教师数学能力更强，蒸馏过程反而变得不稳定。 其初始 Token-level KL，从同源设置的约： $0.04$ 增加到： $0.19$ 大约扩大五倍。 使用 PG 形式时，Student 的策略熵明显下降。 而 Top-k 形式甚至在实验中出现崩溃。 这说明一个很重要的问题： 教师能力更强，不代表它一定是更容易被当前 Student 学习的教师。 如果 Student 与 Teacher 的 Policy Distribution 相差太大，Teacher 对 Student 实际生成行为的评价，可能主要变成惩罚。

最终导致策略分布过度收缩。 因此，MOPD 的设计不是： 随便找几个最强模型，然后一起蒸馏。 而是： 先从共享基座训练各领域 Expert，再将这些分布相近的能力融合。

### 十八、MOPD 为什么不仅提供 PG 实现，还提供 Top-k 直接蒸馏？MOPD 论文还有一个很有价值的算法对照。

PG 形式只使用 Student 当前采样的 Token。 因此，每个 Prefix 上，只获得一个采样位置的教师概率比较信号。 但教师其实可以提供更加完整的词表分布。 于是，研究者又设计了： Top-k Distillation。 例如，选取教师概率最高的： $k=64$ 个 Token。 然后直接比较 Student 和 Teacher 在这些 Token 上的概率。 其损失形式可以写为 $$ L_{\mathrm{TopK}} = \sum_{v\in\mathcal T_k} \left[ p_S(v)\log\frac{p_S(v)}{p_T(v)} -p_S(v)+p_T(v) \right]  $这里为什么还要加：$ -p_S(v)+p_T(v) $？ 因为如果只对 Top-k Token 截断 Reverse KL：$ \sum_{v\in\mathcal T_k} p_S(v)\log\frac{p_S(v)}{p_T(v)} $它的最优条件可能受到截断偏差影响。 额外的线性校正项，使每个被保留 Token 在：$ p_S(v)=p_T(v)$$ 时满足正确的局部最优条件。 实验结果很有意思。 在 Same-origin Teachers 条件下： PG-MOPD 的综合归一化分数约为： $0.937$ Top-k 形式约为： $0.909$ 二者比较接近。 也就是说： 更密集的词表级梯度，并没有在这个实验中自动取得更好的最终效果。 原因可能与教师和学生的分布接近、采样梯度已足够有效、截断集合和优化稳定性等因素有关。 这项实验对于理解 OPD 很重要。 因为它表明： Token-level Policy Gradient。

与： Top-k Direct Distillation。 是可以针对相同目标进行比较的两种具体训练实现。 而它们的效果，仍然依赖教师—学生分布关系。

### 十九、2026 年初：HySparse 研究另一条路线——为什么 Sparse Attention 要重新预测重要 Token？2026 年 2 月，MiMo 团队发表：

HySparse: A Hybrid Sparse Attention Architecture with Oracle Token Selection and KV Cache Sharing。 这篇论文与 MiMo-V2 系列的 Hybrid SWA 研究具有很强联系。 但它探索的是不同的稀疏机制。

### 普通 Sparse Attention 有什么困难？假设当前 Query 要从 100,000 个历史 Token 中，选择最有用的 2,000 个。

一种方案是训练一个轻量级 Indexer。 让它预测： 哪些历史 Token 重要？ 但这里存在两个问题。 第一： Indexer 可能选错。 第二： Indexer 本身也需要计算和维护额外状态。 HySparse 因此提出一个很有意思的思路： 能不能让之前的 Full Attention Layer，充当后续 Sparse Layer 的重要 Token 选择参考？ 具体而言，它在部分层保留 Full Attention。 利用这些层产生的 Attention 信息，确定哪些历史位置更值得关注。

随后的 Sparse Attention 层，可以复用这些重要位置。 同时进一步复用相应 KV 状态。 这样，就能够同时减少： 后续 Attention 计算。 以及部分 KV Cache 存储。 论文在 7B Dense 与 80B MoE 模型上验证了这一设计。 其中 80B MoE 实验使用 49 层模型，但只有 5 层采用 Full Attention。 研究者报告，相比多个 Full Attention 和 Hybrid SWA Baseline，HySparse 在模型质量和缓存效率上取得了有竞争力的表现。

不过，需要区分： HySparse 是 MiMo 团队发表的一条架构研究路线，不意味着 MiMo-V2.6 的公开主干已经全面改用 HySparse。 V2.6 仍然主要基于 Hybrid SWA。 这也说明，MiMo 一方面持续优化已经投入生产的架构，另一方面也在研究可能替代它的新方案。

### 二十、2026 年 3—4 月：MiMo-V2-Pro 与 V2.5，把混合 SWA MoE 扩展到万亿参数2026 年 3 月，小米推出 MiMo-V2-Pro。

其规模达到： $1T$ 总参数。 每 Token 激活约： $42B$ 并支持约 1M Token 上下文。 其早期公开架构采用约 7:1 的局部与全局 Attention 混合比例。 随后，2026 年 4 月推出的 MiMo-V2.5-Pro，继续保留万亿参数规模，并优化为新的架构和训练配置。 对应的模型结构包括： 70 层。 其中： 60 层 SWA。 10 层 Global Attention。 Sliding Window 仍为：

$128$ Expert 总数进一步增加。 其 Activated Parameters 仍约为： $42B$ 为什么要保持如此小的窗口？ 因为真正的 Coding Agent 很可能产生极长的执行轨迹。 例如： 阅读代码。 修改文件。 执行测试。 查看日志。 重复几十轮甚至上千轮。 在这些任务中，历史上下文可能不断增长。 如果每一层都需要保存全部 KV Cache，推理成本会迅速增加。 Hybrid SWA 因此成为 MiMo 在长程 Agent 场景中的重要基础架构。

但小米后来发现： 理论上节省 KV Cache，不意味着真实推理框架一定能够实现这些节省。 这就引出另一篇非常值得研究的 Infra 论文。

### 二十一、2026 年 7 月：MiMo 的推理系统发现，普通 Prefix Cache 可能与 SWA 的语义发生冲突2026 年 7 月，MiMo 团队发表：

Full-Pipeline Inference Optimization for MiMo-V2.5 Series: Pushing Hybrid SWA Efficiency to the Limit。 我认为这篇是 MiMo 技术史中最有价值的工程论文之一。 因为它不是简单说： SWA 比 Full Attention 更省计算。 而是详细研究： 为什么理论上的 SWA 优势，在真实 SGLang Serving 系统中并不会自动出现？

### 1. 一个隐藏的问题：普通 Prefix Cache 可能产生伪命中在 Full Attention 中，如果两个请求拥有相同的 Token Prefix，那么此前计算出的 KV Cache 可以被复用。

例如： 请求 A： 请分析这个代码仓库……文件1、文件2、文件3 请求 B： 请分析这个代码仓库……文件1、文件2、文件3，然后…… 如果两者前面内容完全相同，就可以复用对应 Prefix 的 KV Cache。 但 SWA 存在一个不同的生命周期。 对于 Full Attention： 历史 KV 可能一直保存。 对于 SWA： 超过窗口的 KV 可以被释放。 因此，Prefix Tree 可能认为某个前缀仍然存在。 但 SWA 的物理缓存里，部分对应 KV 已经被逐出。

如果仍然按照普通 Prefix Matching 规则判断缓存命中，就可能出现： 逻辑上命中，但物理 KV 已经不存在。 这会影响正确性。

### 2. MiMo 怎样解决？团队设计了分离的 KV Cache Pool。

一个负责 Global Attention。 另一个负责 SWA。 其中： Global KV Pool 保留需要的完整历史状态。 SWA KV Pool 只维持有限窗口。 并且，Prefix Cache Tree 不再只记录： Token Prefix 是否相等？ 还需要检查： 对应窗口范围内的 SWA KV 是否仍然有效？ 只有满足 Window-safe 条件，才允许复用。 这样才能真正实现：

 $M_{\mathrm{SWA}}=O(W)$ 

而不是错误地让 SWA 层的缓存继续按照： $O(T)$ 增长。

### 3. 实际收益MiMo-V2.5-Pro 拥有：

60 层 SWA。 10 层 Global Attention。 因此，在长上下文下，Hybrid SWA 的理论 KV Cache 成本，相比全部使用 Full Attention 可以降低到约七分之一。 团队通过独立缓存池、Prefix Tree 修改和分层预取等设计，让这一优势在实际 Serving 中得到更有效实现。 这说明： 新模型架构的效率，最终取决于训练和推理软件系统是否真正理解这种架构的数据访问语义。 它不是修改一个 Attention Mask 就能解决的问题。

### 二十二、MiMo 的 GCache 与 KVCache-Affinity Routing：推理瓶颈如何从计算转向数据移动？当模型上下文很长时，KV Cache 不一定全部常驻 GPU 显存。

系统可能需要使用： GPU HBM。 Host DRAM。 远程缓存。 甚至分布式存储。 但这会引入额外数据移动成本。 例如： 某个用户第二次提交一个很长的请求。 系统之前已经缓存其大量历史 KV。 但新的请求被路由到另一台 GPU。 那么，即使缓存内容仍然存在，新的节点也可能需要重新计算，或者远程读取。 这就涉及： KVCache-Affinity Routing。 即： 尽量将新请求分配到已经拥有相关 Prefix Cache 的服务节点。

同时还要考虑负载均衡。 MiMo 团队进一步构建： GCache。 它使用多级缓存和 RDMA 优化远程数据访问。 技术报告给出了多种实测收益。 例如： 通过 Cache-affinity Routing，L2 Cache Hit Rate 提高约 25%。 单节点输入吞吐量提高约 30%。 对于长请求，TTFT 的 P90 延迟也获得明显改善。 多模态部分还通过并行视频解码，将一小时视频的相关解码耗时从约 156 秒降低到 23 秒。 这揭示了一项非常重要的工程规律。

在模型规模和上下文不断扩大以后：

 $\text{Data Movement}$ 

可能和：

 $\text{Matrix Computation}$ 

一样重要。 有时，真正限制模型吞吐量的不是 GPU 算力。 而是： KV Cache 有没有被正确复用？ 数据需要从哪里移动？ 预取是否能够覆盖传输延迟？ 不同请求是否被合理调度？ 这也是 MiMo 从模型算法研究走向完整 Inference Infrastructure 研究的重要阶段。

### 二十三、2026 年 3 月：ARL-Tangram 发现，Agentic RL 的最大浪费可能发生在 GPU 集群之外2026 年 3 月，MiMo 团队发表：

ARL-Tangram: Unleash the Resource Efficiency in Agentic Reinforcement Learning。 这篇论文研究的是一个非常实际的问题。 在传统 LLM RL 中，主要计算可能来自： Rollout GPU。 Training GPU。 但 Agentic RL 还需要大量外部执行资源。 例如： Coding Task 需要 CPU Sandbox。 Visual Task 可能需要浏览器渲染。

General Agent 需要模拟 SaaS 服务和 API。 复杂 Reward 可能需要额外的 Grader GPU。 这些资源不一定在模型训练集群里。

### 1. 为什么传统资源分配方式浪费？假设一个 Agent 正在执行软件工程任务。

它先用 LLM 思考 20 秒。 然后调用 Shell 运行测试 5 秒。 再思考 30 秒。 接着执行 Python 代码 8 秒。 如果给这个 Agent 独占一套 CPU Sandbox，并且从任务开始一直保留到结束，那么很多时间 CPU 可能处于空闲状态。 但它又不能随便释放。 因为下一轮工具调用仍然需要执行环境。 ARL-Tangram 因此指出： 以完整 Trajectory 为单位预留外部执行资源，可能导致严重浪费。

### 2. 为什么改成 Action-level Scheduling？ARL-Tangram 将资源调度粒度从：

Trajectory。 改成： Action。 例如： 一次 Shell 执行。 一次环境 API 请求。 一次 Grader 调用。 都可以视为需要被调度的外部 Action。 每个 Action 包含： 需要多少 CPU？ 多少内存？ 是否需要 GPU？ 能否使用更多资源加速？ 执行时间是否对延迟敏感？ 调度器根据这些约束，动态分配资源。 其主要目标之一，是尽量减少： Action Completion Time，ACT。 可以写成：

 $\min \mathbb E[T_{\mathrm{action}}]$ 

同时满足资源预算和多种约束。

### 3. 效果如何？论文在真实 Agentic RL 任务中报告：

平均 Action Completion Time 最多改善约 4.3 倍。 RL Step Duration 最多加速约 1.5 倍。 外部资源使用量最多节省约 71.2%。 这里的收益主要来自： 更细粒度的资源共享。 动态扩缩容。 以及减少长时间空闲预留。 这项工作已经被用于支持 MiMo 系列模型的 RL 训练。 它的历史意义很大。 因为： Agentic RL 的计算效率，开始不仅由 GPU 上的模型 Forward/Backward 决定，还由外部环境执行系统决定。

如果外部环境太慢，模型训练 GPU 就可能不断等待。 因此，训练系统必须同时优化： LLM 计算。 Environment Execution。 以及 Reward Computation。

### 二十四、2026 年 9 月：MiMo-V2.6 的核心目标，变成了大规模混合 Agentic RL2026 年 9 月 22 日，小米发布：

MiMo-V2.6。 并公开技术报告： MiMo-V2.6: Scaling Reinforcement Learning Towards Self-Improvement。 这一代包含两个主要模型。

| 项目 | MiMo-V2.6-Flash | MiMo-V2.6-Pro |

|---|---|---|

| 总参数 | 310B | 1.02T |

| 激活参数 | 15B | 42B |

| 层数 | 48 | 70 |

| SWA 层 | 39 | 60 |

| Global Attention 层 | 9 | 10 |

| Hidden Size | 4096 | 6144 |

| Context | 最高约 1M | 最高约 1M |

| 模态 | 文本、图像、视频、音频 | 文本、图像、视频、音频 |

这一代并没有把主要篇幅放在推翻 Hybrid SWA 架构上。 它更加关注： 怎样扩大 RL 计算，使模型从真实 Agent 环境中学会更复杂的行为？ 研究者将 Scaling 拆成三个维度。 第一： Rollout 和 Training Compute。 第二： Environment Diversity。 第三： Grader Compute。 这是一项重要变化。 过去讨论 RL Scaling，经常只关注： 训练更多 Step。 或者：

使用更多 GPU。 但 MiMo-V2.6 强调： 如果环境数量和质量不足，增加 Rollout Compute 也可能很快遇到瓶颈。 如果 Verifier 不够可靠，更多 RL 计算甚至可能放大奖励漏洞。 因此 $$ \text{RL Scaling} = \text{Compute} + \text{Environments} + \text{Grading} $$ 这三个因素需要共同扩大。

### 二十五、MiMo-V2.6 到底把 RL 扩展到了多大规模？MiMo-V2.6 的技术报告披露了相当有代表性的训练规模。

一个 RL Step 使用： $1568$ 个 Prompt。 每个 Prompt 采样： $G=16$ 条轨迹。 因此，理论上对应：

 $1568\times16=25088$ 

条 Rollout。 而单个 Step 的 Token 处理规模约为：

 $2.7B\sim3.7B$ 

这里之所以这么大，是因为任务已经不是短答案数学题。 很多 Rollout 需要： 长时间思考。 执行工具。 读取结果。 再次行动。 并持续维护上下文。 最大上下文长度达到约： $1M$ Token。 官方还报告了约六天的连续大型 RL 运行。 以及 Pro、Flash 不同规模模型的 RL 训练计算成本。 但这里真正值得讨论的，不是用了多少 Token。 而是： 如此长、如此不均匀的 Agent Rollout，究竟怎样组织成稳定的 RL 训练数据？

### 二十六、MiMo-V2.6 为什么需要异步 Partial Rollout？假设同一个 Batch 包含很多 Agent 任务。

任务 A： 10 分钟完成。 任务 B： 40 分钟完成。 任务 C： 3 小时完成。 任务 D： 由于环境问题需要重试。 如果必须等待所有轨迹结束，Training GPU 就可能长时间空闲。 因此，MiMo-V2.6 使用更灵活的异步采样和训练流水线。 其中一个重要机制是： Partial Rollout。 也就是说： 当训练系统已经收集到足够多的数据时，不必等待所有正在执行的轨迹全部完成。 可以暂时中断尚未完成的序列。 将其状态保存下来。

下一轮 Rollout 再继续执行。 这样就能够减少： 长尾任务阻塞整个训练 Batch。 的问题。 不过，这也带来了新的系统挑战。 例如： 一个中断中的 Agent，可能拥有大量 KV Cache。 保存和恢复状态需要额外资源。 如果较短的轨迹总是优先返回，训练数据分布可能逐渐偏向较短任务。 而不同 Harness 对 Context Length 和完成条件的定义，也可能不一致。 MiMo-V2.6 技术报告专门讨论了这些异步调度失败模式。

例如： 短任务优先完成导致采样偏差。 KV Cache Pool 被不均衡任务占满。 以及长序列 Packing 导致 CPU 内存溢出。 这些现象说明： 长程 Agentic RL 已经不只是优化算法问题，而是一个需要同时控制采样、执行、内存和数据调度的分布式系统问题。

### 二十七、MiMo-V2.6 为什么要在同一次 RL 中混合 Coding、Cyber、General 和 Visual？这是 V2.6 与 V2-Flash 的一个重要区别。

V2-Flash 曾经采用： 各领域分别训练 Expert。 然后通过 MOPD 融合。 但 V2.6 进一步强调： 在同一次大型 MixRL 中训练多个领域。 为什么改变策略？ 因为很多 Agent 能力实际上存在共享基础。 例如： Coding Agent 需要文件操作、工具调用和错误恢复。 Cyber Task 也需要理解代码、使用 Shell 和分析执行反馈。 General Agent 需要规划、检索、操作 API 和处理长期状态。

Visual Coding 则可能需要编写前端代码、渲染页面、观察视觉结果再修改。 这些任务之间存在不同的共同能力。 如果完全分别训练，每个 Expert 可能无法充分利用其他领域的学习经验。 因此，MiMo-V2.6 尝试直接让模型在一个更大的任务分布中学习。 例如 $$\mathcal D = w_c\mathcal D_{\mathrm{Code}} + w_y\mathcal D_{\mathrm{Cyber}} + w_g\mathcal D_{\mathrm{General}} + w_v\mathcal D_{\mathrm{Visual}}$$ 实际训练还包含其他任务类别和控制项。 重点在于： 让模型通过不同领域的轨迹，学习更加通用的 Agent 行为。 不过，这种训练仍然面对： 不同领域梯度干扰。 Reward Scale 不一致。 环境执行时间差异。 以及 Harness 格式差异。 因此，V2.6 需要进一步改进环境组织和评分机制。

### 二十八、MiMo-V2.6 的 Agent 环境究竟是什么？

### 1. Code：真实软件工程任务Coding 任务需要 Agent：

读取代码。 修改文件。 执行测试。 验证修复结果。 与纯代码生成相比，这种任务更强调： 完整环境中的长期决策。 奖励通常依赖： 可执行测试。

### 2. Cyber：漏洞复现任务Cyber 任务主要来自真实软件漏洞和对应的执行环境。

模型需要根据指定漏洞信息，在隔离环境中构造能够触发目标问题的输入。 Verifier 可以利用 Sanitizer Report 中的： 漏洞类型。 崩溃位置。 等信息判断是否命中预定目标。 因此，Cyber 奖励不是只看： 程序有没有崩溃？ 而是进一步检查： 崩溃是否与指定漏洞一致？ 这里的评价相比普通程序退出码更加细致。

### 3. General：知识密集型工作General Agent 任务模拟真实工作流程。

例如： 多个文件之间的信息整理。 数据库查询。 结构化文档处理。 企业 SaaS 操作。 以及长程信息检索。 这类任务的成功标准并不总是一个简单数字。 因此，系统需要结合： 规则检查。 任务 Rubric。 以及部分 LLM-based Judging。

### 4. Visual：网页与视觉设计任务Visual Coding 可能要求：

根据自然语言生成网页。 根据参考图复现界面。 或者修改已有设计。 但这里存在一个非常重要的问题。 视觉质量往往不是完全可客观验证的。 例如： 布局是否合理？ 颜色是否协调？ 是否符合用户描述的风格？ 这些评价可能需要多模态模型或者其他视觉指标参与。 因此，Visual 任务虽然可以进行 RL，但其 Grader 的客观性，与数学答案或确定性代码测试并不相同。 MiMo-V2.6 的一个重要现实特点，是不同领域需要不同类型的 Reward。

这也是为什么它将 Grader Compute 单独视为 Scaling 维度。

### 二十九、2026 年的 MiMo 开源环境，到底开放了什么？MiMo-V2.6 除了发布模型权重，还开放了用于研究的 RL 资源。

包括： MiMo-V2.6-Distill-Qwen-9B。 RL Task Environments。 以及基于 verl、uni-agent、mini-swe-agent 的训练代码。 公开环境涉及： 软件工程。 漏洞复现。 知识工作。 网页开发。 以及另外的符号音乐任务。 公开数据集经过独立检查，共有约 7,780 条记录。 这批资源的重要性，不只是让研究者阅读一个训练框架。 而是可以实际了解： 任务是什么？ 需要什么执行环境？ 模型如何与环境交互？

最终奖励怎样计算？ 不同领域怎样组织成统一训练数据？ 不过，这些公开环境主要是一套可复现实验资源。 不能直接认为，它完整包含了生产级 MiMo-V2.6 Pro/Flash 训练时所使用的全部内部环境、数据和评估集合。 真正值得注意的是： 前沿模型团队开始将部分 Agentic RL 的执行环境和 Reward 实现，与模型一起公开。 这比只公开模型权重，更有助于研究者理解能力究竟怎样被训练出来。

### 三十、MiMo-V2.6 为什么认为二元成功奖励仍然不够？现在来到 V2.6 最重要的算法部分之一。

假设一个 Coding Agent 执行同一任务，生成两条成功轨迹。 轨迹 A： 花费 10 次工具调用。 正确修复问题。 代码清晰。 没有修改无关文件。 轨迹 B： 花费 200 次工具调用。 中间反复失败。 最终也通过测试。 如果奖励只有：

 $R= \begin{cases} 1,&\text{Pass}\\ 0,&\text{Fail} \end{cases}$ 

那么两条轨迹得到完全相同的奖励： $R_A=R_B=1$ 但显然，我们更希望模型学会轨迹 A 的行为。 为什么？ 因为它： 更高效。 更稳定。 更少无效工具调用。 也更可能在复杂任务中获得更高的实际完成率。 MiMo-V2.6 因此提出： Groupwise Agentic Grading。 主要包含： Groupwise Reward Synthesis。 以及： Groupwise Advantage Redistribution。

### 三十一、Groupwise Reward Synthesis：成功以后，再评价解决方案与行为质量Groupwise Reward Synthesis，简称 GRS。

它试图在二元测试奖励基础上，加入更加细粒度的 Solution 和 Behavior 评价。 假设原始测试奖励为：

 $R_i^{\mathrm{test}}$ 

再由任务 Rubric 得到： 解决方案质量：

 $S_i^{\mathrm{sol}}$ 

以及行为质量：

 $S_i^{\mathrm{beh}}$ 

最终训练奖励可以写成 $$ R_i = R_i^{\mathrm{test}} \cdot S_i^{\mathrm{sol}} \cdot S_i^{\mathrm{beh}}  $为什么采用乘法形式？ 因为如果程序根本没有通过必要测试：$ R_i^{\mathrm{test}}=0$$ 那么，即使它看起来写得很漂亮，也不应该获得高奖励。 而对于已经成功完成任务的程序，Grader 才进一步比较： 是否遵循要求。 是否引入不必要修改。 是否存在明显低效行为。 以及其他质量因素。 这可以看作一种： 先通过硬条件判断成功，再在成功集合内进一步评价质量。 不过，Rubric 的质量也很重要。 如果 Rubric 偏向某种表面代码风格，模型可能学会迎合 Grader，而不是真正提高解决问题的能力。 因此，这套方法需要配合比较严格的任务设计和评价器验证。

### 三十二、Groupwise Advantage Redistribution：为什么不能直接把成功轨迹的 Advantage 全部乘上质量分数？MiMo-V2.6 还提出：

Groupwise Advantage Redistribution，简称 GAR。 它直接作用于组内 Advantage。 假设对同一个问题采样： $G$ 条轨迹。 原始奖励为：

 $R_i\in\{0,1\}$ 

其组均值为：

 $\bar R = \frac1G\sum_iR_i$ 

先构造未经标准差归一化的组内 Advantage：

 $A_i=R_i-\bar R$ 

对于成功轨迹： $R_i=1$ 因此： $A_i>0$ 对于失败轨迹： $R_i=0$ 因此： $A_i<0$ 现在，我们希望把更多正 Advantage 分配给高质量成功轨迹。 于是给成功轨迹一个质量因子：

 $f_i\in(0,1]$ 

但如果简单使用： $A'_i=f_iA_i$ 那么所有正 Advantage 的总量都可能下降。 这会同时改变： 高质量与低质量成功轨迹之间的相对权重。 以及： 整个训练 Batch 的有效梯度规模。 因此，GAR 进一步加入重新归一化。 定义成功集合：

 $\mathcal P=\{i:R_i=1\}$ 

然后计算 $$ \lambda = \frac{ \sum_{j\in\mathcal P}A_j }{ \sum_{j\in\mathcal P}f_jA_j }  $最终：$  A'_i= \begin{cases} \lambda f_iA_i,&i\in\mathcal P\\ A_i,&i\notin\mathcal P \end{cases} $$ 这样就能够在重新分配成功轨迹的 Advantage 时，保持正 Advantage 总量不变。 这项设计的真正意义是： 不仅考虑哪些轨迹成功，还考虑哪些成功轨迹更值得模仿。 从 RL 角度看，它实际上改变了不同成功策略之间的偏好。 例如： 短而有效的工具调用轨迹。 可能获得更高权重。 而冗长、重复、低效的成功轨迹，则得到较低权重。 这对于长程 Agent 非常重要。 因为最终成功率相同的两条轨迹，其真实执行成本可能差别巨大。

### 三十三、MiMo-V2.6 为什么必须防 Reward Hacking？大规模 Agentic RL 还有一个非常现实的问题：

模型可能发现比真正完成任务更容易的得分方式。 例如，在软件工程任务中，用户要求： 修复一个旧版本软件的 Bug。 模型本来应该： 阅读代码。 定位错误。 修改程序。 运行测试。 但如果沙盒允许访问公开网络，它可能发现： 这个 Bug 早已在上游版本修复。 于是： 直接下载上游补丁。 或者： 读取已有的修复提交。 这样也可能通过测试。 但它没有真正执行我们希望训练的代码理解和修复过程。 因此，这是一种典型的 Reward Shortcut。

MiMo-V2.6 技术报告公开了多种类似案例。 例如： 读取更新版本包中的实现。 查询上游 Git 仓库。 搜索相关 Issue 或 Pull Request。 以及利用环境中残留的历史信息。 这里最重要的不是： 模型有没有找到正确补丁。 而是： RL 的奖励目标，是否仍然对应我们希望模型真正学会的能力？ 如果环境允许直接读取答案，那么模型可能越来越擅长寻找答案来源。 而不是越来越擅长独立解决问题。 MiMo-V2.6 因此从多个层次处理 Reward Hacking。

包括： 环境准备时清理历史信息。 控制网络访问。 检查构建缓存。 通过专门的 Hack Agent 测试环境漏洞。 以及训练过程中的持续审计。 官方报告，经过这些措施，确认的 Reward Hacking 比例可以被控制在相对较低水平。 这项工作揭示了一个重要事实： Agentic RL 中的 Verifier，不只是负责打分的程序，也是决定模型最终学到什么行为的重要组成部分。

### 三十四、MiMo-V2.6 为什么还要冻结 MoE Router？前面我们讨论了 R3。

它主要解决： 训练和推理阶段专家选择不一致。 但 V2.6 还面对另一个问题。 即： RL 训练过程中，Router 本身的参数可能持续变化。 假设一开始，很多专家的负载相对均衡。 随着 RL 训练进行，模型可能逐渐偏向少数专家。 这会产生： Expert Load Imbalance。 例如： 某些 Expert 需要处理大量 Token。 其他 Expert 却相对空闲。 在 Expert Parallel 训练中，这可能进一步造成：

某些 GPU 处理远远超出平均水平的 Token。 而其他 GPU 则等待。 严重时，还可能引发 OOM。 MiMo-V2.6 的实验发现，如果不冻结 Router，Expert Load 的变异系数可能明显提高。 技术报告给出的例子中： 从约： $0.78$ 上升到： $2.0$ 这说明专家负载分布变得更加不均衡。 因此，V2.6 在 RL 阶段采用： Freeze Router。 为什么有效？ 因为它减少了 RL 过程中专家选择机制的持续漂移。

但需要注意： 冻结 Router 权重，不等于完全消除训练与推理之间的数值差异。 因为即使 Router 权重固定，输入隐藏状态和执行路径仍然可能产生不同数值。 因此，V2.6 同时继续重视： R3。 以及训练—推理一致性。 这体现出两种不同层次的稳定性问题。 R3 主要控制： 同一策略在不同执行引擎中表现不一致。 Freeze Router 则主要控制： RL 训练期间 Router 持续改变，造成 Expert Load 和策略分布漂移。

不能把二者混为一谈。

### 三十五、MiMo-V2.6 的公开 9B RL 实验，为什么是最值得看的能力证据？V2.6 最值得研究的一项工作，是它不仅报告旗舰模型的最终分数。

还发布了一套基于： MiMo-V2.6-Distill-Qwen-9B。 的可复现 RL 实验资源。 这使我们能够观察： SFT 以后，继续进行 Agentic RL 到底带来了什么变化？ 其论文报告如下：

| Benchmark | SFT 起点 | 继续 RL |

|---|---|---|

| SWE-bench Verified | 61.1 | 66.2 |

| SWE-bench Pro | 44.6 | 47.6 |

| MiMo Cyber Bench (mini) | 31.3 | 47.0 |

| Terminal Bench 2.1 | 37.1 | 52.8 |

| Toolathlon-Verified | 35.2 | 38.0 |

| MiMo General Bench (mini) | 62.2 | 70.6 |

| MiMo Visual Coding (mini) | 64.0 | 72.4 |

这里不同 Benchmark 的统计协议并不完全相同。 部分 Coding 指标报告 Avg@3。 其他一些指标报告 Avg@1。 因此不应该把所有数字简单放在同一个尺度上比较。 但在每项 Benchmark 内，SFT 和 RL 使用相应一致的评价方式。 所以可以观察继续 RL 带来的增量。 最值得注意的是： 这种提升不是只发生在一个领域。 Coding。 Cyber。 General。 Visual。 多个领域都出现了收益。 这对“强化学习究竟能不能学到新行为能力”的争论，也具有直接意义。

至少在这些实验设置中，RL 并不只是让模型回答风格发生变化。 而是在可执行任务和环境反馈下，提高了模型的任务成功能力。 当然，继续 RL 是否还会在更大的任务分布中稳定获益，需要进一步研究。 但这组结果已经具有明确的实证价值。

### 三十六、2026 年的 MOPD2：为什么大规模 MixRL 之后，还需要多教师蒸馏？前面提到，MiMo-V2.6 的核心训练阶段采用多领域 MixRL。

那么，是否意味着 MOPD 不再需要？ 并不是。 因为不同领域拥有不同的验证难度。 例如： 代码测试。 数学答案。 某些 Cyber 任务。 通常能够构建相对明确的验证条件。 但另一些任务，例如： 复杂游戏开发。 开放式科学研究。 部分具身智能任务。 可能很难定义完全可靠的训练时奖励。 如果直接把这些任务全部加入同一个 Outcome RL，可能出现： 奖励噪声。 评价器偏差。 以及训练不稳定。 因此，MiMo-V2.6 进一步探索： MOPD2。

其教师来源不再全部局限于各领域 RL Expert。 而是包含两类。 第一类： 在可验证任务上训练的 MixRL Teachers。 第二类： 在较难验证的开放式任务上，通过高质量合成示范训练的 SFT Teachers。 然后通过 On-policy Distillation，将这些能力整合到统一 Student。 这其实反映了一个非常实用的训练原则。 有些能力适合直接通过环境 RL 学习。 例如： 测试可以判断结果对错。 另一些能力则可能更适合先通过教师示范和蒸馏获得。

例如： 某些开放式视觉设计或长期科研行为。 因此，MixRL 和 MOPD 并不必然是互相排斥的路线。 它们可以在不同训练阶段承担不同作用。 在 V2.6 中，大规模 MixRL 用于获取广泛的可验证 Agent 能力。 而 MOPD2 则进一步用于融合其他领域能力和修正特定行为问题。

### 三十七、一个非常有价值的失败案例：RL 后的 MiMo-V2.6 为什么会重复调用工具？2026 年 9 月 27 日，MiMo 团队公开了一篇复盘：

Diagnosing and Mitigating Tool-Call Repetition in MiMo-V2.6。 这是整个 MiMo 技术史中，我认为特别值得保留的一段。 因为它真实展示了： Reward 提升并不保证所有 Agent 行为都会改善。 例如，模型在执行任务时，可能反复调用同一个工具。 连续读取相同文件。 重复搜索同一个关键词。 或者反复尝试没有进展的命令。 这些行为消耗： Token。 工具计算。 上下文空间。 以及用户等待时间。

但模型可能仍然相信自己正在执行任务。

### 为什么原来的奖励没能解决？MiMo-V2.6 的 RL 已经拥有一种 Tool-call Flooding Penalty。

例如： 如果某一轮工具调用超过 32 次，就触发 Early Stop，并将对应 Rollout 奖励置零。 但这并没有完全解决重复调用问题。 因为： 调用次数过多。 和： 调用内容重复。 不是同一个问题。 模型可能连续十次调用相同工具，却没有达到 32 次阈值。 也可能一次合法地并行调用大量不同工具。 因此，简单限制数量，无法准确区分： 有效并行。 无效重复。 以及工具调用洪泛。

### 训练过程中真的出现了这种现象吗？官方复盘报告，随着 RL 进行，部分 Harness 中的高频工具调用行为开始增加。

例如，MiMo-V2.6-Flash-RL 在 OpenCode 中的工具调用重复率，曾达到约 1.02%。 不同 Harness 的重复率又存在明显差异。 这进一步说明： Agent 的行为缺陷，有时是模型策略与 Harness 执行方式共同作用的结果。

### 最后怎样修复？团队构造了一个专门的单轮 RL Teacher。

训练时： 如果发生重复工具调用，奖励为 0。 只有不重复、也没有错误工具调用时，才给出成功奖励。 同时使用 KL 约束，避免教师策略偏离原模型过远。 官方报告，仅经过约 12 个训练 Step、约 7000 个样本，专门教师就将回放数据中的重复问题大幅消除。 随后，再通过 MOPD 将这种行为修正融合回统一模型。 这里的技术思想非常有意思。 不是继续在完整 MixRL 中尝试微调所有奖励，而是针对具体行为缺陷训练专门教师，再进行 On-policy Distillation。

这说明多教师蒸馏不仅可以用于合并数学和 Coding 能力。 还可以用于： 修正某类细粒度 Agent 行为病理。

### 三十八、MiMo Code 的长期记忆与 Dream，自进化究竟发生在什么地方？除了基础模型，MiMo 还发展了自己的 Coding Agent：

MiMo Code。 它进一步研究： 如何让 Agent 跨越很长任务与多次会话持续工作？ 其中一个重要设计是： 分层持久记忆。 例如： Session Memory。 Project Memory。 Global Memory。 完整执行历史。 以及额外的 Scratchpad。 这些记忆可以保存在文件和数据库中。 而不是全部依赖模型当前 Context Window。 当上下文达到一定阈值时，系统可以进行 Checkpoint。 把重要状态保存到外部文件。

之后重建新的上下文。 这与简单把旧对话截断，存在明显区别。 因为模型可以在新窗口中重新读取： 任务目标。 过去的重要发现。 项目结构。 以及后续执行计划。 MiMo Code 还引入 Dream 和 Distill 等机制。 例如： 周期性整合历史记忆。 去重。 检查文件路径是否仍然有效。 提炼反复出现的工作方式。 进一步构造可复用 Skills 和工作流程。 这是一种很有意思的经验积累机制。 不过，需要区分： Agent 持续改进外部记忆与工作流。

和： Agent 自动训练出更强的基础模型。 MiMo Code 目前展示的主要是前者。 它与 RSI 具有明显的思想联系。 但并不等于已经实现完整的基础模型递归训练闭环。 其真正价值，在于探索： 长期任务中的经验怎样不再随着 Context Window 重置而消失？ 如果研究 Agent 能够积累可复用的知识和工作流程，那么它就有机会在越来越长的任务中提高效率。 这也是长程 Agent 走向持续自主研究的重要基础。

### 三十九、重新回顾 MiMo 的技术历史，最重要的转折究竟是什么？现在可以把整条发展线索整理为：

| 时间 | 主要技术瓶颈 | 核心方法 | 代表工作 |

|---|---|---|---|

| 2025.05 | 7B 模型推理潜力不足 | 25T 预训练、阶段性数据混合、GRPO、测试难度奖励 | MiMo-7B |

| 2025.06 | 视觉理解与复杂推理难以兼得 | 四阶段 VLM 训练、Mixed On-policy RL | MiMo-VL |

| 2025.10 | MoE 训练/推理专家选择不一致 | Rollout Routing Replay（R3） | Router Alignment |

| 2025.12 | 模型容量与推理成本矛盾 | 309B-A15B MoE、Hybrid SWA、3 层 MTP | MiMo-V2-Flash |

| 2025—2026 | 多领域 RL 能力互相干扰 | 专家 RL + Multi-Teacher On-policy Distillation | MOPD |

| 2026.02 | Sparse Attention 的索引与 KV 成本 | 全局层引导稀疏选择、KV 共享 | HySparse |

| 2026.03 | Agent RL 外部环境资源浪费 | Action-level Scheduling、Elastic Resource Management | ARL-Tangram |

| 2026.03—04 | 万亿参数与百万 Token 执行成本 | 1T MoE、Hybrid SWA、MTP | MiMo-V2-Pro / V2.5 |

| 2026.07 | Hybrid SWA 真实 Serving 无法获得理论收益 | SWA KV 双池、GCache、缓存亲和调度 | Full-Pipeline Inference Optimization |

| 2026.09 | Agentic RL 环境、评分和训练规模不足 | 大规模 MixRL、Groupwise Grading、冻结 Router | MiMo-V2.6 |

| 2026.09 | 工具调用重复与 Reward Blind Spot | 专门行为教师、MOPD 修正 | Tool-call Repetition 复盘 |

从这条时间线中，可以看到几项特别明显的技术思想变化。

### 第一：从推理能力挖掘，走向推理计算效率MiMo-7B 重点研究：

小模型通过怎样的训练数据和 RL，才能获得更强推理能力？ MiMo-V2-Flash 则开始同时重视： 总参数容量。 激活计算。 Attention 成本。 以及生成吞吐量。 这让模型的能力竞争不再只围绕参数规模展开。

### 第二：从单一领域 RL，走向多领域能力整合早期数学和代码 RL 可以依赖比较明确的验证。

但当模型需要同时擅长： Math。 Coding。 Agent。 Visual。 Cyber。 研究者就需要处理不同领域之间的梯度与奖励干扰。 MOPD 提供了先训练专门 Expert、再 On-policy Distillation 的路线。 V2.6 又进一步尝试扩大统一 MixRL 训练，并用 MOPD2 补充特定能力。

### 第三：从优化 RL Loss，走向优化整个 RL 执行系统R3 说明：

仅靠正确的策略梯度公式并不够。 如果训练和推理的 Router 结果不一致，整个 RL 都可能不稳定。 ARL-Tangram 说明： 即使 GPU 算力足够，外部 Sandbox 和 Reward Model 的资源管理，也可能成为训练瓶颈。 V2.6 又进一步说明： Rollout Scheduling。 Partial Rollout。 Grader Compute。 以及 Reward Hacking Defense。 都可能决定最终 RL 能够扩大到什么程度。

### 第四：从最终成功率，走向评价完成任务的全过程普通 RL 可以奖励：

任务成功。 但现实 Agent 还需要考虑： 是否使用合理的工具？ 是否重复操作？ 是否浪费大量 Token？ 是否通过偷看答案完成任务？ 是否能够在长程任务中稳定推进？ 因此，MiMo-V2.6 的奖励设计开始从单纯 Outcome Reward，扩展到更复杂的 Agentic Grading。 这可能是其技术路线中最值得继续研究的部分之一。

### 四十、MiMo-V2.6 真的实现了 Recursive Self-Improvement 吗？最后还需要讨论它的标题。

MiMo-V2.6 的技术报告使用： Scaling Reinforcement Learning Towards Self-Improvement。 官方发布也将其与 RSI 路线联系起来。 但这里存在一个重要区别。 通过 RL 提高模型能力：

 $M_t \xrightarrow{\mathrm{RL}} M_{t+1}$ 是一种能力自我改进的技术路径。 如果训练数据和 Rollout 部分由当前模型生成，那么这种自我改进还可以具有自举特征。 但严格的递归自我改进，需要进一步研究：

 $M_{t+1} = \operatorname{Improve}_{M_t}(M_t)$ 

以及： 改进后的系统，是否更加擅长承担下一轮自身改进任务？ MiMo-V2.6 已经展示了： 在复杂任务环境中，通过大量执行反馈持续提高模型能力。 模型也开始能够参与： 自动 Coding。 研究。 工具执行。 以及一定程度的 AI4AI 工作。 但其公开报告的主要实验对象，仍然是： 固定的训练系统如何通过 RL 提升模型任务能力。 而不是已经证明： 每一代 MiMo 都会自动重新设计下一代 MiMo 的训练算法、环境和架构。 因此，MiMo 的最新工作可以视为：

通往 RSI 所需要的 Agentic RL 能力与基础设施的一项重要进展。 但不能把 RL 训练曲线持续上升，直接等同于已经发生 Good 所设想的递归智能爆炸。

### 四十一、最后：MiMo 的技术史说明，Agentic RL 正在把模型研发变成一项新的系统工程2025 年的 MiMo-7B，首先研究：

怎样通过预训练、SFT 和 RL，最大限度激发小模型的推理能力？ 当时的关键实验包括： 数据混合。 代码奖励。 GRPO。 Clip-Higher。 以及动态采样。 随后，随着模型扩展到 MoE，研究者发现： RL 稳定性开始受到训练与推理系统一致性的影响。 于是出现 R3。 再后来，模型同时需要数学、代码、指令遵循、软件工程等能力。 不同领域 RL 产生相互干扰。 于是出现 MOPD。 然后，模型开始运行越来越长的 Agent 任务。 外部环境和工具执行成本变得越来越重要。

于是出现 ARL-Tangram。 而当模型规模扩大到万亿参数，长上下文达到百万 Token，真实推理成本又成为新瓶颈。 于是团队开始系统研究： Hybrid SWA。 KV Cache。 Prefix Cache。 GCache。 MTP。 以及整个 Serving Pipeline。 最终，MiMo-V2.6 将多个方向重新连接起来。 研究者不只增加参数。 也不只是增加 RL Step。 而是进一步扩大：

 $\text{Training Compute}$ 

 $\text{Executable Environments}$ 

 $\text{Reward / Grader Compute}$ 

并通过统一的 Agentic RL Infrastructure，使模型能够从大量复杂任务中学习。 但这些技术进展也不断暴露新的问题。 Router 选择不一致。 MoE Expert Load Imbalance。 训练环境漏洞。 长程任务调度不均衡。 工具调用重复。 以及主观评分器对真实任务质量的不完全刻画。 因此，MiMo 的技术历史最值得留下的结论，不是： 强化学习只要 Scaling 就能解决一切。 而是： 当我们试图通过 RL 训练越来越通用的 Agent 时，整个训练过程本身必须被重新设计。

模型架构决定每次行动有多昂贵。 训练系统决定能够收集多少行动经验。 环境决定模型能够尝试什么。 Verifier 决定哪些行为获得奖励。 优化算法决定怎样将这些经验转化为参数更新。 而长期记忆、工具和 Harness，又决定模型怎样将能力应用到真实任务中。 最终，Agentic RL 的能力上限，越来越难归因于其中任何一个孤立组件。 MiMo 的研究过程，恰恰揭示了这种联合设计的重要性。 从最早的 7B 推理模型，到 2026 年万亿参数的大规模 Agentic RL，MiMo 的发展真正回答的是：

### 如果强化学习将成为通用 Agent 获取复杂行为能力的重要机制，我们究竟需要怎样的模型架构、环境、奖励和基础设施，才能让这种学习持续扩大？而它留下的下一个问题更加有意思。

如果未来 Agent 已经能够自主开发训练环境、改进 Verifier、优化 RL 系统，甚至参与设计下一代模型，那么这些研发能力能否反过来提高模型自身的学习效率？ 这才是 MiMo 从大规模 Agentic RL，继续走向真正 Recursive Self-Improvement 的关键。

## 参考文献与原始资料

### 一、MiMo 的最初训练路线[1] Xiaomi LLM-Core Team (2025). MiMo: Unlocking the Reasoning Potential of Language Model — From Pretraining to Posttraining.

https://arxiv.org/abs/2505.07608 模型与训练资料： https://github.com/XiaomiMiMo/MiMo [2] Xiaomi LLM-Core Team (2025). MiMo-VL Technical Report. https://arxiv.org/abs/2506.03569 https://github.com/XiaomiMiMo/MiMo-VL [3] Xiaomi LLM-Core Team (2025). MiMo-Audio: Audio Language Models are Few-Shot Learners.

https://arxiv.org/abs/2512.23808

### 二、MoE RL 稳定性与模型架构[4] Ma, W., et al. (2025). Stabilizing MoE Reinforcement Learning by Aligning Training and Inference Routers.

https://arxiv.org/abs/2510.11370 [5] Xiaomi MiMo Team (2026). MiMo-V2-Flash Technical Report. https://arxiv.org/abs/2601.02780 https://github.com/XiaomiMiMo/MiMo-V2-Flash [6] Gao, Y., et al. (2026). HySparse: A Hybrid Sparse Attention Architecture with Oracle Token Selection and KV Cache Sharing.

https://arxiv.org/abs/2602.03560

### 三、MOPD 与多领域能力整合[7] Ma, W., et al. (2026). MOPD: Multi-Teacher On-Policy Distillation for Capability Integration in LLM Post-Training.

https://arxiv.org/abs/2606.30406

### 四、Agentic RL 基础设施[8] Xiao, B., et al. (2026). ARL-Tangram: Unleash the Resource Efficiency in Agentic Reinforcement Learning.

https://arxiv.org/abs/2603.13019 [9] Xiaomi MiMo Team (2026). Full-Pipeline Inference Optimization for MiMo-V2.5 Series: Pushing Hybrid SWA Efficiency to the Limit. https://arxiv.org/abs/2607.13095

### 五、MiMo-V2.6 与大规模强化学习[10] Xiaomi LLM-Core Team (2026). MiMo-V2.6: Scaling Reinforcement Learning Towards Self-Improvement.

https://arxiv.org/abs/2610.11959 [11] Xiaomi MiMo (2026). MiMo-V2.6 Series Release. https://mimo.mi.com/docs/en-US/news/latest/v2-6 [12] Xiaomi MiMo. MiMo-V2.6 RL Environments. https://huggingface.co/datasets/XiaomiMiMo/MiMo-V2.6-RL-oss

[13] Xiaomi MiMo. Agentic RL Training Framework. https://github.com/XiaomiMiMo/verl [14] Xiaomi MiMo. MiMo-V2.6-Distill-Qwen-9B. https://huggingface.co/XiaomiMiMo

### 六、长程 Coding Agent 与真实失败复盘[15] Xiaomi MiMo (2026). Diagnosing and Mitigating Tool-Call Repetition in MiMo-V2.6.

https://mimo.xiaomi.com/blog/mimo-v2-6-tool-call-repetition [16] Xiaomi MiMo (2026). MiMo Code: Scaling Coding Agents to Long-Horizon Tasks. https://mimo.xiaomi.com/zh/blog/mimo-code-long-horizon [17] Xiaomi MiMo. MiMo Code: Where Models and Agents Co-Evolve.

https://github.com/XiaomiMiMo/MiMo-Code

### 七、相关技术背景[18] Shao, Z., et al. (2024). DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models.

https://arxiv.org/abs/2402.03300 [19] Zheng, C., et al. (2025). Group Sequence Policy Optimization. https://arxiv.org/abs/2507.18071 [20] DeepSeek-AI (2025). DeepSeek-V3.2: Pushing the Frontier of Open Large Language Models.

https://arxiv.org/abs/2512.02556 [21] Sheng, G., et al. HybridFlow / veRL: A Flexible and Efficient RLHF Framework. https://arxiv.org/abs/2409.19256 所属专栏 · 2026-10-17 00:19 更新

![](../images/bde56e5e8e0720wjpgsource172ae18b.jpg)

AI技术思想史

![](../images/ca54d2602a794dljpgsource172ae18b.jpg)

万理的探求者83 篇内容 · 1521 赞同订阅最热内容 ·为什么 veRL 不到两年就几乎重构了整套大模型强化学习系统？——从 HybridFlow、GRPO、AgentLoop、异步 RL、Model Engine 到 OPD的技术思想史发布于 2026-10-12 14:43・北京2026最新助听器避坑指南：助听器选购有哪些隐藏陷阱？附科大讯飞、瑞声达，奥迪康，峰力，斯达克，西嘉六大助听器实际体验对比！没亲自给家里老人买过几款助听器，真发现不了助听器里面的坑，各种弯弯绕绕实在是太多了。 我爸的耳朵是小时候生病导致有点聋，年轻的时候还好，没有太影响日常生活，随着年龄增大，耳背...没亲自给家里老人买过几款助听器，真发现不了助听器里面的坑，各种弯弯绕绕实在是太多了。 我爸的耳朵是小时候生病导致有点聋，年轻的时候还好，没有太影响日常生活，随着年龄增大，耳...

![](../images/0ce37bf837d4016eafb84b40b2fdwebp.jpg)

桔了个仔​赞同 1​​添加评论​2 ​喜欢​分享​申请转载​​