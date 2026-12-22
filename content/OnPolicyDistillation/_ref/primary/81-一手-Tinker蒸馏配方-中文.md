# 模型蒸馏——Tinker 官方文档中译

> 原文：https://tinker-docs.thinkingmachines.ai/cookbook/recipes/distillation/
> 中文全译，命令与路径保持原文。

蒸馏指一类由教师模型监督学生模型训练的方法，通常比单独训练学生更高效。我们在 OpenThoughts3、DeepMath 和 Tulu3 数据集上提供 off-policy 和 on-policy 蒸馏配方。具体来说，我们提供了复现 On-Policy Distillation 博客实验所需的脚本，都可以用 Tinker 以 LoRA 运行。（注：博客中的助手回合是用 Qwen3-8B 重新生成的。）

## 蒸馏用于推理

我们的结果可以通过以下步骤复现：先在 OpenThoughts3 上做 SFT，再在 DeepMath 上做 on-policy distillation。

### 监督微调

我们观察到：rank-128 LoRA 在 3000 步后 AIME'24 约 65%。LoRA 学习率用 1e-3，全量微调用 1e-4。

```
python -m tinker_cookbook.recipes.distillation.off_policy_reasoning \
    model_name=Qwen/Qwen3.5-9B-Base \
    learning_rate=1e-3 \
    batch_size=128 \
    lora_rank=128 \
    wandb_project=cookbook_distillation
```

### On-policy distillation

我们观察到：rank-128 LoRA 在 200 步、16K token rollout 后 AIME'24 约 76.7%。On-policy distillation 实验的学习率：LoRA 用 1e-4，全量微调用 5e-5。

```
python -m tinker_cookbook.recipes.distillation.on_policy_distillation \
    model_name=Qwen/Qwen3.5-9B-Base \
    teacher_model=Qwen/Qwen3.5-9B \
    load_checkpoint_path=tinker://b89f6676-49c4-53ed-9788-2e0c81a9eabf:train:0/weights/final \
    dataset=deepmath \
    learning_rate=1e-4 \
    groups_per_batch=512 \
    lora_rank=128 \
    max_tokens=16384 \
    wandb_project=cookbook_distillation
```

这个脚本也可用于复现 Discussion 一节的实验——先跑 RL 得到合适的教师检查点即可。上述 AIME'24 分数的评测参数为 temperature=1.0, top_p=1.0, top_k=-1, max_tokens=64000。

### 检查点

上述脚本在不同 LoRA rank 下的结果检查点：

| 阶段 | Rank 8 | Rank 32 | Rank 128 |
|---|---|---|---|
| SFT | tinker://414d30d0… | tinker://1a32513a… | tinker://b89f6676… |
| On-policy distillation | tinker://52f1ee62… | tinker://00a05e59… | tinker://de58946a… |

（完整路径见原文。）加载检查点的方法见上面的 on-policy distillation 启动命令示例。

## 蒸馏用于个性化

这一节我们跑了：在内部文档 + 重采样 Tulu3 数据上做 SFT，然后在 Tulu3 prompt 上做 on-policy distillation。实验中 IF-eval 约在 100 步内恢复，其他设置下预计也类似。使用这个脚本需要提供你自己的 SFT 初始化：

```
python -m tinker_cookbook.recipes.distillation.on_policy_distillation \
    model_name=Qwen/Qwen3.5-9B-Base \
    teacher_model=Qwen/Qwen3.5-9B \
    load_checkpoint_path=tinker://YOUR_SFT_INITIALIZATION \
    dataset=tulu3 \
    learning_rate=1e-4 \
    groups_per_batch=64 \
    lora_rank=128 \
    wandb_project=cookbook_distillation
```

## 多轮工具使用蒸馏

上述配方是单轮的——学生对每个 prompt 生成一个回答，并收到对教师的 KL 信号。这对推理和聊天有效，但工具使用任务需要多轮交互：agent 调用工具、观察结果、迭代。本配方把 on-policy distillation 扩展到基于 Harbor 沙盒环境的多轮工具使用回合。

### 架构

多轮蒸馏复用三层基础设施：

- **tool_use 库**（`tinker_cookbook/tool_use/`）：通用 agent-工具交互。@tool 装饰器定义工具，build_agent_tool_env() 从工具 + renderer + 奖励函数创建 token 级 RL 环境。AgentToolMessageEnv 管理消息级回合循环（追加 assistant 消息 → 执行工具调用 → 检查终止）。
- **harbor_rl 配方**（`tinker_cookbook/recipes/harbor_rl/`）：把 tool_use 应用到 Harbor 沙盒任务。HarborBashTool 把沙盒包装成 @tool 装饰的 bash 命令；HarborEnvGroupBuilder 创建带任务特定评分（HarborReward）的沙盒环境。
- **多轮蒸馏**（`tinker_cookbook/recipes/distillation/harbor_multiturn.py`）：HarborDistillationDatasetBuilder 继承 HarborDatasetBuilder，传入 reward_fn=zero_reward（恒返回 0.0）以覆盖默认的 HarborReward。唯一训练信号是对教师的 KL 散度。环境提供的 token（system prompt、用户消息、工具响应、assistant 头）在训练中被 mask 掉——只有学生生成的 token 计入损失。

### 数据准备

本配方使用 Harbor 沙盒任务：

- 下载：`uvx harbor datasets download ...`（落在 `~/.cache/harbor/tasks/`）
- 加载：`tinker_cookbook.recipes.harbor_rl.launch_terminal_bench` 里的 `load_terminal_bench_tasks()`
- 自定义任务：任何带 `environment/Dockerfile` 和 `tests/test.sh` 的 HarborTask

HarborTask 格式与沙盒协议的完整细节见 `tinker_cookbook/recipes/harbor_rl/README.md`。

### On-policy distillation（Harbor）

```
python -m tinker_cookbook.recipes.distillation.on_policy_distillation_harbor_multi_turn \
    model_name=moonshotai/Kimi-K2.6 \
    teacher_model=moonshotai/Kimi-K2.6 \
    max_turns=10 \
    group_size=4 \
    groups_per_batch=8 \
    learning_rate=1e-4 \
    lora_rank=8 \
    max_tokens=2048 \
    max_trajectory_tokens=24576 \
    temperature=1.0 \
    kl_penalty_coef=1.0 \
    sandbox_timeout=600 \
    command_timeout=120 \
    save_every=5 \
    eval_every=5 \
    wandb_name=cookbook-multiturn-onpodi
```

### 补充说明

**奖励计算**：on-policy distillation 使用的环境没有奖励（既没有正确性也没有格式奖励）。唯一监督来自最小化对教师的 KL。可以 optionally 提高 kl_discount_factor 来优化折扣后的未来 KL，但我们一般没观察到它能改进表现。

**多教师蒸馏**：每个数据集可以定义自己的教师模型和 batch 大小（groups_per_batch）：

```
{
    "dataset_builder": RLDatasetBuilder,
    "teacher_model": {
        "base_model": str,            # 例如 "Qwen/Qwen3.6-27B"
        "load_checkpoint_path": str | None  # 例如 "tinker://<unique_id>/sampler_weights/final"
    },
    "groups_per_batch": int
}
```

训练器会从每个配置采样，再把各数据集的 batch 拼成训练 batch。这就可以用来跑多教师蒸馏（尽管我们博客里没有展示）：

```
python -m tinker_cookbook.recipes.distillation.on_policy_multi_teacher \
    model_name=Qwen/Qwen3.5-9B \
    learning_rate=1e-4 \
    deepmath_groups_per_batch=256 \
    tulu3_groups_per_batch=256 \
    lora_rank=128 \
    wandb_project=cookbook_distillation
```