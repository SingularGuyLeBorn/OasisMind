# verl On-Policy Distillation Trainer README 中译

> 原文：https://github.com/verl-project/verl/tree/main/examples/on_policy_distillation_trainer
> 中文全译。

这个 trainer 联合训练学生模型：一边做策略梯度式的 on-policy rollout，一边对一个由独立 Ray 集群提供服务的冻结教师模型计算蒸馏损失。与纯用教师生成数据做 SFT 相比，on-policy distillation 通常能在相同算力预算下弥合更多师生差距。

## 标准脚本

| 脚本 | 教师 | 模态 | 推理 | 训练 | 平台 |
|---|---|---|---|---|---|
| `run_qwen3_8b_fsdp.sh` | 单教师 | 文本 | vLLM | FSDP | NVIDIA |
| `run_qwen3_8b_megatron.sh` | 单教师 | 文本 | vLLM | Megatron | NVIDIA |
| `run_qwen3_vl_8b_fsdp.sh` | 单教师 | 视觉语言 | vLLM | FSDP | NVIDIA |
| `run_qwen3_8b_mopd_fsdp.sh` | 多教师 | 文本 + 视觉语言 | vLLM | FSDP | NVIDIA |

单教师脚本可通过环境变量 `STUDENT_MODEL` 和 `TEACHER_MODEL` 覆盖模型对。MOPD 脚本提供逐教师覆盖项。

## 关键开关

- `distillation.enabled=True`
- `distillation.teacher_models.teacher_model.model_path=<HF 路径>`（单教师）
- `+distillation.teacher_models.<名称>.{key,model_path,num_replicas,inference.*}`（多教师）
- `distillation.distillation_loss.loss_mode={k1, k3, forward_kl_topk, forward_kl_topk_tail, ...}`
- `distillation.distillation_loss.use_policy_gradient=True|False`
- `distillation.distillation_loss.topk=64`