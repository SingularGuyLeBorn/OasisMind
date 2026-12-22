# On-Policy Distillation（在线策略蒸馏）——Thinking Machines Lab 原文中译

> 原文：Kevin Lu & Thinking Machines Lab, 2025 年 10 月
> 链接：https://thinkingmachines.ai/blog/on-policy-distillation/
> 本文为参考素材的中文全译，公式、数字、链接保持原文。

大模型能在专注的领域做到专家水平，这是几种能力叠加的结果：对输入的感知、知识检索、计划选择和可靠执行。这需要一整套训练方法，大致可以分成三个阶段：预训练教通用能力，比如语言使用、广泛推理和世界知识；中期训练（mid-training）灌输领域知识，比如代码、医学数据库或公司内部文档；后训练引出目标行为，比如指令遵循、数学推理或聊天。

经过更强训练的小模型，在其专精领域里常常超过更大的通用模型。小模型有很多好处：可以本地部署（隐私或安全考虑）、更容易持续训练和更新、推理成本更低。要利用这些好处，就得为训练的后期阶段选对方法。

对「学生」模型做后训练的方法可以分成两类：

- **On-policy（在线策略）训练**：从学生模型自己采样轨迹，并给这些轨迹某种奖励。
- **Off-policy（离线策略）训练**：依赖外部来源的目标输出，学生学着去模仿。

比如我们想训练一个小模型解数学题。可以用强化学习做 on-policy 训练：给学生的每条 rollout 打分，看它是否解对了。打分可以由人来做，也可以由一个能可靠答对的「教师」模型来做。On-policy 训练的长处是：因为在自己的样本上训练，学生能更直接地学会避免错误。

但 RL 有个大缺点：反馈非常稀疏——无论一条轨迹用了多少 token，每个训练回合只教固定数量的比特。在上面的例子里，学生只知道「21」是错的答案，然后更新以避开它刚才那条轨迹。但它不知道错误究竟出在哪一步，是运算顺序错了还是算术本身错了。

这种反馈稀疏性让 RL 在很多应用里效率很低。

Off-policy 训练通常用监督微调（SFT）：在一组精选的任务标注样本上训练。这些标注样本可以来自一个已被证明擅长该任务的教师模型。我们可以用一种叫**蒸馏**的机制：训练学生去匹配教师模型的输出分布。我们在教师轨迹上训练——包括中间思考步骤在内的完整生成 token 序列。可以用教师在每一步的完整下一 token 分布（常叫「logit 蒸馏」），也可以只用采样出的序列。实践中，采样序列给出教师分布的无偏估计，得到同一个目标。学生朝着序列里的每个 token 更新，更新幅度与它自己生成该 token 的意外程度成正比（下图里颜色越深表示越意外）。

用大模型教师做蒸馏已被证明在很多任务上有效：训练小模型遵循指令（Alpaca, Taori et al. 2021）、做数学和科学推理（OpenThoughts, Guha et al. 2025）、从病历里抽取临床信息（Vedula et al. 2025）、进行多轮对话（Ding et al. 2023）。这些蒸馏数据集往往是开源的。

Off-policy 训练的缺点是：学生学习的是教师经常出现的上下文，而不是学生自己会遇到的上下文。这会造成**误差累积**：如果学生早期犯了一个教师从不会犯的错误，它就会偏离训练时见过的状态，而且越偏越远。当我们关心学生在长序列上的表现时，这个问题尤其尖锐。要避免这种偏离，学生必须学会从自己的错误里恢复。Off-policy 蒸馏的另一个问题是：学生可能学会模仿教师的风格和自信，却未必学到教师的事实准确性（The False Promise of Imitating Proprietary LLMs, Gudibande et al. 2023）。

如果你学下棋，on-policy RL 相当于没有教练地自己下棋：输赢反馈直接来自你自己的对局，但每场只反馈一次，也不告诉你哪几步贡献了结果。Off-policy 蒸馏则相当于看大师下棋——你看到极强的棋着，但它们出现在新手几乎不会遇到的棋局里。我们想把 RL 的 on-policy 相关性和蒸馏的稠密奖励信号结合起来。学下棋的话，这相当于有个老师给你自己的每一步棋打从「臭棋」到「妙手」的分。对 LLM 后训练来说，这就是 on-policy distillation。

## On-policy distillation——两者兼得

On-policy distillation 的核心思想是：从学生模型采样轨迹，用一个高水准教师给每条轨迹的每个 token 打分。回到上面的数学例子，on-policy distillation 会给解答的每一步评分——惩罚那些导致学生走到错误答案的步骤，强化做对的步骤。

本文探索 on-policy distillation 在这类任务上的应用：训练数学推理模型，以及训练兼具领域知识和指令遵循的助手模型。我们把它用在已经从预训练和中期训练获得基础能力的模型上。我们发现它是一种便宜而强大的后训练方法，把 on-policy 训练的优势和稠密奖励信号结合了起来。

| 方法 | 采样 | 奖励信号 |
|---|---|---|
| 监督微调（SFT） | off-policy | 稠密 |
| 强化学习（RL） | on-policy | 稀疏 |
| On-policy distillation | on-policy | 稠密 |

我们的工作受到 DAGGER（Ross et al. 2010）的启发——那是一种迭代式 SFT 算法，包含教师对学生访问过的状态的评价。它也接近过程奖励建模（Let's Verify Step by Step, Lightman et al. 2023）——一种给学生思维链每一步打分的 RL 方法。我们延续了 Agarwal et al.（2023）和 Gu et al.（MiniLLM, 2023）以及 Qwen3 团队（Qwen3 技术报告, 2025）的 on-policy distillation 工作。

借助 Tinker 训练 API，我们复现了 Qwen3 的结果：用 on-policy distillation 以 RL 零头的成本在推理基准上达到同等表现。实现步骤可以在 Tinker cookbook 里跟着做。

## 实现

### 损失函数：reverse KL

On-policy distillation 可以用多种损失函数给学生轨迹评分（各种选择见 Agarwal et al. 的分析）。为简单起见，我们选逐 token 的 reverse KL——在同一个前序轨迹的条件下，学生分布 $\pi_\theta$ 与教师分布 $\pi_\text{teacher}$ 之间的散度：

$$
\text{KL}\Bigl(\pi_\theta \lvert\rvert \pi_\text{teacher}\Bigr) = \mathbb{E}_{x \sim {\pi_\theta}} \Bigl[ \log \pi_\theta(x_{t+1} | x_{1..t}) - \log \pi_\text{teacher}(x_{t+1} | x_{1..t}) \Bigr]
$$

我们的奖励函数最小化 reverse KL，推动学生在它自己所处的每个状态上逼近教师的行为。当学生与教师行为完全一致时，reverse KL 为零。

为简单起见，我们用零折扣因子：在任何给定的时间步，学生只优化紧随其后的下一个 token，不考虑未来 token。折扣因子大于零在数学上更正确，但实践中我们没发现它能改进表现，所以取零。

Reverse KL 与 RL 有天然的协同：RL 通常优化的正是由奖励模型诱导的某种序列级 reverse KL。但与实践中多数奖励模型不同，reverse KL 是「无法被钻空子」的——低 KL 总是对应着教师视角下理想行为的高概率。Reverse KL 还有另外两个有用的性质：它是「mode seeking」的（学到教师这一种特定行为，而不是把分布摊到几个次优选项上），并且能减少 exposure bias（暴露偏差）。

这种方法带来显著的算力节省。因为不需要等 rollout 采样完才能算奖励，我们可以用更短的或部分的 rollout 训练。查询教师的 log 概率也只需大模型做一次前向，而轨迹由更小更便宜的学生生成。我们也不需要单独的奖励或标注模型。把蒸馏式逐 token 奖励与序列级环境奖励结合可能有额外好处，这是值得探索的未来方向。

### 示意

下面是一条真实的学生错误轨迹被教师评分的例子。这个例子来自 SimpleBench，关键在于模型要观察到题目前提是重要的：正确答案是「B. 0」，因为冰块在煎锅里会融化。学生 Qwen3-4B-Instruct-2507 错把它当成纯数学题，没有考虑物理情境。深红色的 token 对应更高的 reverse KL，也就是教师模型 Qwen3-235B-A22B-Instruct-2507 给出更高惩罚的 token。可以看到，教师惩罚的是那些把学生带偏的短语的开头 token——直观上对应引导推理的关键「分叉 token」（参考 Beyond the 80/20 Rule, Wang et al. 2025）。

最终答案虽然错了，却没有被惩罚——因为在整个前序序列的条件下，它是完全可以预测的。

### 伪代码

我们在 Tinker 的 RL 脚本之上实现 on-policy distillation，该脚本已经实现了采样、奖励计算和策略梯度式训练。对使用 KL 正则的 RL 实现来说，我们的实现其实只是一行改动：把正则模型换掉。

1. **初始化教师客户端**。Tinker API 可以轻松为不同模型创建不同客户端，不用操心模型引擎的利用率。我们用采样客户端，因为不需要在教师模型上反传 logprobs。
2. **采样轨迹**。像在 RL 里一样从学生采样 rollout。采样过程中，RL 本来就会计算学生的 logprobs $\log \pi_\theta(x)$，用于重要性采样损失。
3. **计算奖励**。用 compute_logprobs 查询教师客户端，得到教师在学生所采 token 上的 logprobs $\log \pi_\text{teacher}(x)$。

本文所有实验都没有考虑 logit（top-k）蒸馏——它可以进一步提高算力效率。然后用它计算 reverse KL。
4. **用 RL 训练**。把逐 token 优势设为 reverse KL 的负值，调用 RL 的重要性采样损失函数更新学生模型。

```
# 初始化教师客户端 (main):
teacher_client = service_client.create_sampling_client(
    base_model=teacher_config.base_model,
    model_path=teacher_config.load_checkpoint_path,
)

# 采样轨迹 (main):
trajectories = do_group_rollout(student_client, env_group_builder)
sampled_logprobs = trajectories.loss_fn_inputs["logprobs"]

# 计算奖励 (compute_teacher_reverse_kl):
teacher_logprobs = teacher_client.compute_logprobs(trajectories)
reverse_kl = sampled_logprobs - teacher_logprobs
trajectories["advantages"] = -reverse_kl

# 用 RL 训练 (train_step):
training_client.forward_backward(trajectories, loss_fn="importance_sampling")
```

下面的实验里，我们一般把 on-policy distillation 用在已经过特定领域知识中期训练的模型上。这类训练提高学生生成教师分布内 token 的概率，但通常远不足以复现教师的表现。用 forward KL 的 SFT 为新 token 提供支持集，reverse KL 方法随后在这个初始化的支持集内做 mode seeking。在后面的个性化例子里我们会看到：相关 token 的生成概率常常从零开始，因为学生缺乏任何相关领域知识。

## 蒸馏用于推理

我们用蒸馏训练 Qwen3-8B-Base 的数学推理，教师是 Qwen3-32B。两者都是 Tinker 当时支持的模型，可以用 Tinker cookbook 复现。（2026 年 6 月更新：这两个模型已从 Tinker 下线，cookbook 改用 Qwen3.5-9B-Base 作学生、Qwen3.5-9B 作教师，实验仍可复现。）

### Off-policy 蒸馏

如上所述，我们所有实验都以 off-policy 蒸馏形式的中期训练开始——在教师生成的样本数据集上做 SFT。数学推理用的数据集是 OpenThoughts-3，由 QwQ-32B（类似 Qwen3-32B 的推理模型）生成的推理问答集合。在 40 万条 prompt 上全量微调学生（Qwen3-8B-Base），AIME'24 达到 60%。也可以用 LoRA，但在大数据量训练时落后于全量微调。各种情况下我们都看到：性能呈对数线性增长——早期的提升便宜，后面的提升昂贵。

大约前 5-10 万条 prompt 之后，性能沿可预测的对数线性缩放曲线走。

我们可以把这个 40 万 prompt 微调出的模型当作检查点，再尝试各种后训练方法提升它。比如比较把 AIME'24 从 60% 提到 70% 各需要多少投入。默认做法是继续用更多 prompt 微调，延续 off-policy 蒸馏。按对数线性趋势外推，大约 200 万条 prompt 能达到 70%。

这个外推要求缩放律不失效，并不容易保证；但也有大规模 off-policy 蒸馏把 8B 模型推过 70% 的实例（OpenThoughts-3、DeepSeek-R1-0528-Qwen3-8B，后者达 86%）。旧模型 Qwen2.5-7B/14B 在 80 万条 R1 蒸馏 prompt 后分别达到 55.5% 和 69.7%。我们可以把这个外推当作 off-policy 蒸馏成本效益的乐观估计。

### 强化学习

Qwen3 技术报告在类似的 SFT 初始化之上，用 17,920 GPU 小时的 RL 达到 67.6%。很难直接和蒸馏成本比较，但在一些关于 SFT 训练栈的合理假设下，这大致相当于 200 万条 off-policy 蒸馏 prompt 的成本。

| 方法 | AIME'24 | GPQA-Diamond | GPU 小时 |
|---|---|---|---|
| Off-policy 蒸馏 | 55.0% | 55.6% | 未报告 |
| + 强化学习 | 67.6% | 61.3% | 17,920 |
| + On-policy 蒸馏 | 74.4% | 63.3% | 1,800 |

（来自 Qwen3 技术报告表 21。）Qwen 团队还报告了用 on-policy distillation 以 RL 十分之一的成本达到 74.4 的更高分，这也是我们工作的灵感来源。下面我们在自己的基础设置里复现它。

### On-policy distillation

作为 off-policy 蒸馏或 RL 的替代，我们按上述方法跑 on-policy distillation。实际教师用的是 Qwen3-8B，因为它表现略好；但为了比较算力，我们仍按 32B 模型测 FLOPs。从 40 万 SFT 检查点出发，on-policy distillation 大约 150 步就达到 AIME'24 70%。150 步对应约 7.7 万条 prompt；每条 prompt 采 4 个样本。on-policy distillation 的算力效率显著高于 SFT，对 LoRA 模型尤其明显：rank=32 时，LoRA 在 SFT 后落后全量微调 13%，但在 on-policy distillation 后只落后 6%。

跨方法比较算力并不简单，因为训练、采样和 log-prob 计算的成本比例随实现差异很大。下面按 FLOPs 计算成本，这对能有效并行的方法不利——尤其会高估 log-prob 计算的实际成本。

| 方法 | AIME'24 | 教师 FLOPs | 学生 FLOPs | 相对 SFT-2M 的成本效率 |
|---|---|---|---|---|
| 初始化：SFT-400K | 60% | 8.5×10^20 | 3.8×10^20 | – |
| SFT-2M（外推） | ~70%（外推） | 3.4×10^21 | 1.5×10^21 | 1× |
| 强化学习 | 68% | – | – | ≈1× |
| On-policy distillation | 70% | 8.4×10^19 | 8.2×10^19 | 9-30× |

当 SFT 数据集现成（如 OpenThoughts-3）或成本可摊到多次训练时，基线成本降低 9 倍。这时我们没把教师 FLOPs 计入 off-policy 训练，但计入了 on-policy，因为必须跑教师模型来算学生轨迹的 log-probs。由于这部分计算可以便宜地并行到多卡，按 GPU 小时算的成本降低接近 18 倍。

但更常见的情形是：我们要在新任务上训小模型，而现成 off-policy 蒸馏数据集不存在。如果把教师模型的全部成本算进 off-policy 蒸馏（包括从教师采样的成本），总成本降低约为 30 倍。

## 蒸馏用于个性化

除了把小模型在常见任务上训到高水准，蒸馏的另一个用途是个性化。例子包括：遵循特定语气和输出格式，或者工具使用、成本预算这类能力。我们常常想把这些行为和新领域知识结合起来训练。两者同时训通常很难，轻量微调往往不够（Unfamiliar Finetuning Examples Control How Language Models Hallucinate, Kang et al. 2024），因而需要更大的中期训练。在新知识之上学习后训练行为需要复杂的后训练栈，通常包含专有数据和奖励模型。

前沿实验室能用这套方法，但其他从业者很难或极昂贵地复现。本节展示 on-policy distillation 可以有效用于后训练专门行为。它也适用于持续学习或「测试时训练」：在部署后更新模型而不回退基础性能。我们的例子是一个用公司内部文档做过中期训练的模型。

### 训练内部助手

定制模型的常见目标是充当助手：既懂某个领域的专家知识，又有可靠的助手行为。两者可能需要分别训练，尤其当领域知识无法只靠预训练数据学到，或者学它会干扰行为时。我们的例子是公司内部助手，有两个要求：

1. 模型懂这个领域（公司文档）。预训练模型从没见过该公司的内部文档，无论多大都只能猜。我们用内部知识召回评测（「internal QA」）测量。
2. 模型有很强的后训练行为，即指令遵循。用常用的 IF-eval 测量（Zhou et al. 2023）。

### 学新知识会损坏已有行为

这次我们从 Qwen3-8B 出发，而不是 base 模型。Qwen3-8B 经过后训练，具备助手技能，比如指令遵循和 RL 推理。已有研究表明这类强化学习只训练原模型的小子网络（Mukherjee et al. 2025），因此当网络再在大数据量上训练时可能很脆弱。我们研究这种损坏的程度，以及目标行为如何恢复。

为减少这类灾难性遗忘，中期训练的常见做法是混入原模型预训练分布的「背景数据」（Midtraining Bridges Pretraining and Posttraining Distributions, Liu et al. 2025）。但我们拿不到 Qwen3 的预训练分布，所以考虑一个更强也更贵的基线：取 Tulu3（Ivison et al. 2024）的 prompt——一个广泛聊天与指令遵循数据集——用 Qwen3-8B 重新采样，充当聊天背景数据。

这种由 Qwen3-8B 采样的「on-policy」背景数据相当于 forward KL 正则，在中期训练全程强化模型原有行为。我们发现用 Qwen3-8B 采样比 Qwen3-32B 更能保住聊天能力，说明数据来源很敏感；类似的 on-policy SFT 结果也见于 Chen et al.（Retaining by Doing, 2025）。我们推测这种方法可能比拿到原始预训练数据分布更有效，代价是要采样一个大规模数据集。

然后我们在内部文档和聊天数据的不同配比上微调 Qwen3-8B。提高文档数据比例确实直接改善知识。然而，尽管混入至少 30% 聊天数据有助于保住大部分指令遵循能力，但没有任何配比能维持 IF-eval 的原始表现——即使 SFT 数据集 100% 是聊天数据也一样（详见持续学习讨论）。对任何配比，我们都观察到 IF-eval 在微调期间下降。

这妨碍我们用更长训练进一步专精模型。方向性地，我们本来期望过参数化模型在某数据集上训练时只在该数据集上下文里更新行为，不影响其他上下文；但实践中没观察到，原始文档数据上的训练即使在 QA 上下文里也会回退性能。使用线性学习率时，退化最终会随学习率衰减而变平并缓慢恢复，但永远不能完全恢复。另一个常见做法是用 LoRA 约束参数更新以减少灾难性遗忘，但它同样不足以保住 IF-eval，而且 LoRA 学得更少（LoRA Learns Less and Forgets Less, Biderman et al. 2024）。

### On-policy distillation 恢复后训练行为

接下来，我们试图在内部文档微调之后恢复指令遵循行为。这个行为原本由 RL 训出，昂贵且脆弱。我们改用 on-policy distillation：教师用早期版本的模型 Qwen3-8B，prompt 用 Tulu3。注意这个训练阶段与内部文档数据无关，只为恢复指令遵循。用早期版本的模型当教师来「重新唤起」微调中丢失的能力，使 on-policy distillation 非常适合持续学习。我们可以交替进行「新数据微调」和「蒸馏恢复行为」两个阶段，让模型持续学习并保持知识更新。

这种阶段交替方法此前由 Cobbe et al. 探索过（Phasic Policy Gradient, 2020）。

在 70-30 的内部文档/聊天数据配比微调之后，on-policy distillation 几乎完全恢复 IF-eval 表现，且不损失任何知识；我们还观察到聊天能力与内部 QA 表现之间有一些正向迁移。

| 模型 | Internal QA（知识） | IF-eval（聊天） |
|---|---|---|
| Qwen3-8B | 18% | 85% |
| + 中期训练（100% 文档） | 43% | 45% |
| + 中期训练（70% 文档） | 36% | 79% |
| + 中期训练（70%）+ 蒸馏 | 41% | 83% |

本质上，我们把语言模型本身当成了奖励模型：高概率行为得到奖励。这与逆强化学习有联系——高概率行为对应于某个假定的底层偏好模型中的优势奖励（Ng & Russell, 2000）。任何指令微调过的开源权重模型都可以在这个意义上当奖励模型，只需要能访问 compute_logprobs。蒸馏作为整合行为与知识的工具，也被用于混合推理模型（Qwen3）和专家蒸馏（DeepSeek-V3.2-Exp）。正如我们和 Chen et al. 的结果所示，on-policy 学习可能是这类蒸馏式「模型合并」设置的关键工具。

## 讨论

### 稠密监督大幅提高算力效率

RL 和 on-policy distillation 都通过 reverse KL 学习，修剪 base 策略中存在的动作空间。差别在奖励密度。在 LoRA Without Regret 里我们给过一个信息论视角：RL 每个回合只教 $O(1)$ 比特；而蒸馏每个回合教 $O(N)$ 比特，$N$ 是 token 数。能否量化稠密奖励带来的训练效率？我们做了一个直接对照实验：

1. 从 Qwen3-8B-Base 出发（不做额外 SFT）。
2. 在 DeepMath 上跑 RL，流程与 LoRA Without Regret 一致，LoRA rank 128。得到的模型作为蒸馏教师。
3. 从 RL 训出的模型（2）on-policy 蒸馏回 base 模型（1）。

从同一初始化出发，on-policy distillation 用约 7-10 倍更少的梯度步数学到 RL 训出的策略，对应 50-100 倍的算力效率。在模型架构相同（LoRA rank 128）时，蒸馏达到教师水平约快 7-10 倍：reverse KL 降到接近零、AIME 分数在不到 10 个梯度步内恢复，而 RL 用了 70 步。累计算力节省约 50-100 倍。RL 需要在接近评测上下文的长度上训练（让策略学会上下文限制、避免格式惩罚），而蒸馏在更短上下文上也能合理学习——因为「采样完的轨迹」和「还在继续的轨迹」之间没有奖励上的硬截断。

SFT 初始化够强时（即教师策略在学生策略的支持集内）尤其如此；不成立时（如「蒸馏用于推理」），就需要显著更大的 batch。on-policy distillation 用小得多的 batch 也能有效工作，因为每个回合提供多得多的比特，梯度噪声更低。尽管过程监督一般很难用于 RL，这些结果表明：作为大方向，过程监督和稠密奖励有潜力把学习效率提高一个数量级。

这与 Lightman et al. 更早的 RL 研究一致。

### 蒸馏可以有效复用训练数据

对从业者来说，收集大批训练 prompt 又难又耗时，所以我们希望同一批 prompt 能在训练中复用多次。用 RL 时，同一 prompt 训多个 epoch 常常导致对最终答案的简单记忆，大模型尤其明显（不过 Wang et al. 2025 的「单样本 RL」在某些设置下给出了正面结果）。相比之下，on-policy distillation 通过最小化 reverse KL 学习逼近教师的完整分布，而不是记住单个答案。

这让我们能从同一个 prompt 训练出很多样本。我们重复上面的 Qwen3-8B-Base 数学实验，但这次只用数据集中随机选的一条 prompt：

> 求极限：$\lim_{x \to \infty} \sqrt{x} \left( \sqrt[3]{x+1} - \sqrt[3]{x-1} \right)$

我们在这条 prompt 上连续训 20 步，每步 256 条 rollout，共 5120 条被评分的序列。同一 prompt 连续多步训练通常导致过拟合。虽然这样算力效率较低，但我们仍然大致追平了教师模型的表现——尽管只训了一条 prompt。

这个例子里，单条训练样本上的多 epoch 训练就足以把教师的 AIME'24 表现蒸过来。我们的默认配置（也用于个性化实验）是每 batch 64 条 prompt、每条 4 个样本；图中所有方法都是每 batch 256 个样本。注意右图显示的是训练 KL，所以「总共 1 条 prompt」的表现好于「每 batch 1 条 prompt」是自然的。

### RL 搜索的是语义策略空间

我们已经看到 on-policy distillation 能用少得多的训练步数复现 RL 学到的内容。对这个结果的一种解读是：与预训练不同，RL 并没有把大量算力花在梯度步本身。RL 的大部分算力应该被理解为花在**搜索**上——rollout 策略并分配信用——而不是花在更新上。正如 Rich Sutton 在 The Bitter Lesson 里说的：「突破性的进展最终来自基于搜索和学习来扩展算力的对立方法」。预训练通过随机梯度下降探索高维参数空间，需要海量信息，也很难蒸馏——部分因为参数空间对每个网络都有些独特（Lottery Ticket Hypothesis, Frankle & Carbin 2018）。

预训练所需的梯度步极其昂贵耗时。相比之下，RL 应该被理解为在**语义策略空间**里探索。注意策略空间探索和结果空间探索有微妙区别：RL 要求 base 模型一开始就有非零成功率，也就是已经「找到过结果」；策略则在 RL 过程中被精炼，让成功结果更可能出现。每一步，RL 尝试对过去找到的某个策略做一个小修改。它不是在参数空间里探索，而是靠运气「撞上」新策略——在它已有权重集合里随机采样。一旦好策略被找到，蒸馏就是学习它的捷径：on-policy distillation 不需要建模 RL 课程中的中间策略，只需要最终学到的策略。

如果我们只关心最终策略（生产场景里很常见），就不必花算力去建模所有中间策略。

打个比方：在科研里，我们花大量时间和资源寻找答案、探索新想法；一旦结果被发现了，用自然语言教给别人就简单得多。这与直觉性身体技能（比如运动）形成对照——运动技能难教得多，因为知识存在于一种内在语言里（比如肌肉记忆），只有我们自己才懂。运动只能靠反复练习学会。

### On-policy 学习作为持续学习工具

在个性化一节，我们探索了 on-policy distillation 把专门训出的行为重新引入模型的能力。这可以推广到更广的持续学习任务：获得新知识而不降低旧能力。已有工作发现 on-policy 学习（RL）比 off-policy 学习遗忘更少（RL's Razor, Shenfeld et al. 2025）。

但 RL 只塑造行为——它教不好新知识，因此不足以支撑持续学习。上面我们看到 SFT（包括 off-policy 蒸馏）在支撑持续学习上失败，因为它会损坏行为。我们进一步研究并用一个直接例子展示。

和上面类似，我们构造一个数据集：取 Tulu3 的 prompt，用 Qwen3-32B 以温度 1.0 采样，不做其他修改。这个数据集对 Qwen3-32B 的 KL 为零（「真正 on-policy」的 KL=0 数据的重要性在我们前一篇 Defeating Nondeterminism in LLM Inference 里也讨论过）。在这个模型自己的样本数据集上跑 SFT 会发生什么？

结果是：任何大于零的实用学习率都会导致指令遵循评测退化！线性学习率可以防止 forward KL/IF-eval 无限退化，但在学习率衰减到零之前并不能恢复性能。

一种可能的解释是：虽然 KL 散度在期望上为零，但每个有限 batch 的分布在实践中都略有不同。在这些有限 batch 上训练会产生非零梯度更新，使更新后的模型策略偏离原始状态。这个过程让「在自己的样本上训练」随时间变成 off-policy 训练，导致长序列上同样的误差累积与偏离。

而 on-policy distillation 始终保持 on-policy，教师又固定不变，学生会收敛到教师的理想行为，不会像 SFT 那样在自蒸馏设置里退化。这使 on-policy distillation 成为非常有前途的持续学习工具。

## 结论

我们探索了 on-policy distillation 在这类应用上的表现：训练小模型做数学推理，或训练持续学习的助手。我们把它与另外两种后训练方法做了对比：off-policy 蒸馏和 on-policy RL。我们发现 on-policy distillation 两者兼得：on-policy 训练的可靠性能，加上稠密奖励信号的成本效率。后训练是达到前沿模型能力的关键一环。通过学生的 on-policy 采样与教师的稠密监督，on-policy distillation 配方能以高算力 RL 零头的成本达到这些能力。

我们的实现在 Tinker cookbook 里。本文探索的是 on-policy distillation 简单直接的实例，以清楚展示其优势。我们希望继续研究蒸馏的新应用、改进教师监督的新方法，以及提高数据效率和持续学习的途径。在 Thinking Machines，我们的使命是让人们用上兼具前沿性能与适应性、个性化的 AI 模型，on-policy distillation 是实现这一点的有力工具。

## 引用

Lu, Kevin and Thinking Machines Lab, "On-Policy Distillation", Thinking Machines Lab: Connectionism, Oct 2025.
https://thinkingmachines.ai/blog/on-policy-distillation ，DOI: 10.64434/tml.20251026