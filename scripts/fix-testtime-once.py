# 一次性三路改写: 「测试时/测时」按语义分成 TestingTime(第二轴概念) / 推理时(普通推理时刻) / 评测时(跑榜评估)。
# 每行只替换该行内的命中词; 少数「测试时」是「测试 + 时」的假命中(动词测试), 用显式 old->new 改写。
import sys
from pathlib import Path

# (file, line_no, replacement) — 该行所有命中词统一替换为 replacement
LINE_MAP = [
    # ClassicPapers: 经典论文语境
    (r"content\ClassicPapers\2-sutskever阅读清单\2.2-cnn与视觉基础\2.2.1-alexnet.md", 100, "评测时"),
    (r"content\ClassicPapers\2-sutskever阅读清单\2.2-cnn与视觉基础\2.2.1-alexnet.md", 110, "推理时"),
    (r"content\ClassicPapers\2-sutskever阅读清单\2.2-cnn与视觉基础\2.2.5-cs231n.md", 117, "评测时"),
    (r"content\ClassicPapers\2-sutskever阅读清单\2.5-结构记忆与推理\2.5.2-set-to-sequence.md", 46, "推理时"),
    (r"content\ClassicPapers\2-sutskever阅读清单\2.5-结构记忆与推理\2.5.4-relational-rnn.md", 198, "推理时"),
    (r"content\ClassicPapers\2-sutskever阅读清单\2.5-结构记忆与推理\2.5.5-message-passing-neural-network.md", 190, "推理时"),
    (r"content\ClassicPapers\3-补充经典\3.1-状态空间模型\3.1.1-hippo.md", 158, "评测时"),
    # ContinualLearning 场景定义与指标: 任务标识在推理/评测时给不给
    (r"content\ContinualLearning\1-基础与问题定义\1.1-问题设定\1.1.1-场景与术语.md", 452, "推理时"),
    (r"content\ContinualLearning\1-基础与问题定义\1.1-问题设定\1.1.1-场景与术语.md", 458, "推理时"),
    (r"content\ContinualLearning\1-基础与问题定义\1.1-问题设定\1.1.1-场景与术语.md", 758, "TestingTime "),
    (r"content\ContinualLearning\1-基础与问题定义\1.1-问题设定\1.1.1-场景与术语.md", 977, "推理时"),
    (r"content\ContinualLearning\1-基础与问题定义\1.1-问题设定\1.1.1-场景与术语.md", 1056, "推理时"),
    (r"content\ContinualLearning\2-方法体系\2.1-参数与函数约束\2.1.1-正则化方法.md", 654, "评测时"),
    (r"content\ContinualLearning\3-评测与实践\3-评测与实践.md", 82, "评测时"),
    # ContinualLearning TTA/TTT 章节: 第二轴概念一律 TestingTime
    (r"content\ContinualLearning\4-TestingTime适应\4-TestingTime适应.md", 72, "TestingTime "),
    (r"content\ContinualLearning\4-TestingTime适应\4-TestingTime适应.md", 86, "TestingTime "),
    (r"content\ContinualLearning\4-TestingTime适应\4.1-单批适应\4.1-单批适应.md", 10, "TestingTime "),
    (r"content\ContinualLearning\4-TestingTime适应\4.1-单批适应\4.1-单批适应.md", 22, "TestingTime "),
    (r"content\ContinualLearning\4-TestingTime适应\4.1-单批适应\4.1.1-经典TTT与自监督适应.md", 264, "TestingTime "),
    (r"content\ContinualLearning\4-TestingTime适应\4.1-单批适应\4.1.1-经典TTT与自监督适应.md", 287, "TestingTime "),
    (r"content\ContinualLearning\4-TestingTime适应\4.1-单批适应\4.1.1-经典TTT与自监督适应.md", 298, "TestingTime "),
    (r"content\ContinualLearning\4-TestingTime适应\4.1-单批适应\4.1.1-经典TTT与自监督适应.md", 347, "TestingTime "),
    (r"content\ContinualLearning\4-TestingTime适应\4.1-单批适应\4.1.1-经典TTT与自监督适应.md", 396, "TestingTime "),
    (r"content\ContinualLearning\4-TestingTime适应\4.1-单批适应\4.1.1-经典TTT与自监督适应.md", 495, "评测时"),
    (r"content\ContinualLearning\4-TestingTime适应\4.1-单批适应\4.1.1-经典TTT与自监督适应.md", 515, "TestingTime "),
    (r"content\ContinualLearning\4-TestingTime适应\4.1-单批适应\4.1.1-经典TTT与自监督适应.md", 679, "TestingTime "),
    (r"content\ContinualLearning\4-TestingTime适应\4.2-持续适应\4.2.1-持续适应与安全边界.md", 364, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.1-Fast-weights\5.1.1-TTT-layers与fast-weights.md", 490, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.2-块级更新\5.2-块级更新.md", 22, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.2-块级更新\5.2-块级更新.md", 32, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.2-块级更新\5.2-块级更新.md", 40, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.2-块级更新\5.2.1-LaCT与TTT-E2E.md", 367, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.2-块级更新\5.2.1-LaCT与TTT-E2E.md", 379, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.2-块级更新\5.2.1-LaCT与TTT-E2E.md", 383, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.2-块级更新\5.2.1-LaCT与TTT-E2E.md", 459, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.2-块级更新\5.2.1-LaCT与TTT-E2E.md", 531, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.2-块级更新\5.2.1-LaCT与TTT-E2E.md", 559, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.2-块级更新\5.2.1-LaCT与TTT-E2E.md", 577, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.2-块级更新\5.2.1-LaCT与TTT-E2E.md", 593, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.2-块级更新\5.2.1-LaCT与TTT-E2E.md", 613, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.2-块级更新\5.2.1-LaCT与TTT-E2E.md", 629, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.3-序列模型边界\5.3-序列模型边界.md", 40, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.3-序列模型边界\5.3.1-与attention-SSM-RWKV-Titans的边界.md", 569, "TestingTime "),
    (r"content\ContinualLearning\5-TestingTime训练与长上下文\5.3-序列模型边界\5.3.1-与attention-SSM-RWKV-Titans的边界.md", 571, "TestingTime "),
    # essays 持续学习综述: 任务身份在推理时可知/不可知
    (r"content\essays\持续学习与大语言模型-深度综述.md", 70, "推理时"),
    (r"content\essays\持续学习与大语言模型-深度综述.md", 72, "推理时"),
    (r"content\essays\持续学习与大语言模型-深度综述.md", 219, "推理时"),
    # LongHorizonTask
    (r"content\LongHorizonTask\1-定义与评测\1.1-任务结构与能力边界\1.1.2-恢复成本与路径依赖.md", 323, "推理时"),
    (r"content\LongHorizonTask\2-状态记忆与恢复\2.3-递推记忆与状态连续性\2.3.1-LiveMem架构与训练.md", 86, "推理时"),
    # OLMo
    (r"content\OLMo\2-多模态与OCR\2.1-molmo\02-molmo-analysis.md", 317, "TestingTime "),
    (r"content\OLMo\2-多模态与OCR\2.2-molmo2\02-molmo2-analysis.md", 149, "推理时"),
    (r"content\OLMo\3-后训练与奖励模型\3-后训练与奖励模型.md", 51, "TestingTime "),
    (r"content\OLMo\3-后训练与奖励模型\3-后训练与奖励模型.md", 77, "TestingTime "),
    # OnPolicyDistillation
    (r"content\OnPolicyDistillation\4-自蒸馏\4-自蒸馏.md", 63, "TestingTime "),
    (r"content\OnPolicyDistillation\4-自蒸馏\4.2-富反馈与目标校准\4.2.1-SDPO.md", 51, "TestingTime "),
    (r"content\OnPolicyDistillation\4-自蒸馏\4.2-富反馈与目标校准\4.2.1-SDPO.md", 100, "TestingTime "),
    (r"content\OnPolicyDistillation\4-自蒸馏\4.2-富反馈与目标校准\4.2.1-SDPO.md", 160, "TestingTime "),
    (r"content\OnPolicyDistillation\6-有效性验证\6-有效性验证.md", 30, "TestingTime "),
    # StanfordCS336: test-time compute 语境
    (r"content\StanfordCS336\10-第10讲\10.1-主讲义\10.1-主讲义.md", 17, "TestingTime "),
    (r"content\StanfordCS336\12-第12讲\12.2-Agent-Benchmarks\12.2-Agent-Benchmarks.md", 136, "TestingTime "),
    (r"content\StanfordCS336\16-第16讲\16.1-主讲义\16.1-主讲义.md", 401, "TestingTime "),
    (r"content\StanfordCS336\17-第17讲\17.1-主讲义\17.1-主讲义.md", 57, "TestingTime "),
    (r"content\StanfordCS336\4-第4讲\4.3-MLA-Attention\4.3-MLA-Attention.md", 658, "推理时"),
    # model-library kimi 译文: 跑榜时屏蔽 HF 访问
    (r"content\model-library\03-模型家族\02-kimi\kimi-k2-thinking\kimi-k2-thinking-bi.md", 533, "评测时"),
]

# 显式改写: 假命中或需要重组句子的位置 (file, line_no, old, new)
EXPLICIT = [
    # 「研究者设计测试时」= 设计评测的时候
    (r"content\ContinualLearning\3-评测与实践\3.1-指标与任务顺序\3.1.1-评测协议与指标.md", 495,
     "研究者设计测试时已经知道模型行为", "研究者设计评测时已经知道模型行为"),
    # _garden 引号短句与「部署适应」对应
    (r"content\ContinualLearning\_garden.md", 76,
     "「测试时会适应」", "「部署时会适应」"),
    # 「还要测试时序反事实」= 做时序反事实的测试
    (r"content\LongHorizonTask\2-状态记忆与恢复\2.1-目标演化与约束传播\2.1.2-任务栈与验收器编译.md", 142,
     "还要测试时序反事实", "还要做时序反事实的测试"),
    # 「只在某一平台测试时」= 只在某平台做过测试
    (r"content\LongHorizonTask\3-计划执行与系统\3.2-可执行计划与工具语义\3.2.2-可执行策略与因果评测.md", 67,
     "只在某一平台测试时", "只在某一平台做过测试时"),
    # 「模型提出修改测试时」= 改测试用例
    (r"content\LongHorizonTask\3-计划执行与系统\3.2-可执行计划与工具语义\3.2.2-可执行策略与因果评测.md", 119,
     "模型提出修改测试时", "模型提出要改测试用例时"),
    # 「做旁路测试时」= 做旁路验证
    (r"content\LongHorizonTask\4-训练环境与案例\4.1-轨迹生成与策略优化\4.1.2-长轨迹信用分配.md", 227,
     "做旁路测试时", "做旁路验证时"),
]

HIT = __import__("re").compile(r"测试时|(?<!评)(?<!检)(?<!实)(?<!预)(?<!重)(?<!探)(?<!观)(?<!猜)测时")

def main() -> None:
    errors = 0
    for path, lineno, rep in LINE_MAP:
        p = Path(path)
        lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
        i = lineno - 1
        old_line = lines[i]
        if not HIT.search(old_line):
            print(f"MISS\t{path}:{lineno}\t{old_line.strip()[:80]}")
            errors += 1
            continue
        lines[i] = HIT.sub(rep, old_line)
        p.write_text("".join(lines), encoding="utf-8")
    for path, lineno, old, new in EXPLICIT:
        p = Path(path)
        lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
        i = lineno - 1
        if old not in lines[i]:
            print(f"MISS-EXPLICIT\t{path}:{lineno}\t{old}")
            errors += 1
            continue
        lines[i] = lines[i].replace(old, new, 1)
        p.write_text("".join(lines), encoding="utf-8")
    print(f"done, errors={errors}")
    sys.exit(1 if errors else 0)

if __name__ == "__main__":
    main()
