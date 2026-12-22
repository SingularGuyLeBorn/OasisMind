---
title: "On-Policy Self-Distillation - 知乎"
topic: On-Policy Self-Distillation
source: https://zhuanlan.zhihu.com/p/2013921549900612037
author: Taki
votes: 104
chars: 3009
---

​目录收起On-Policy Distillation of Language Models: Learning from Self-Generated Mistakes，ICLR2024Self-Distilled Reasoner: On-Policy Self-Distillation for Large Language Models, 2026/03On-Policy Self-Distillation for Reasoning Compression，2026/03Reinforcement Learning via Self-Distillation, 2602Why Does Self-Distillation (Sometimes) Degrade the Reasoning Capability of LLMs? 2026/03Learning beyond Teacher: Generalized On-Policy Distillation with Reward Extrapolation，2026/02归去, 也无风雨也无晴

---苏轼

串讲一下 On-policy 自蒸馏On-Policy Distillation of Language Models: Learning from Self-Generated Mistakes Self-Distilled Reasoner: On-Policy Self-Distillation for Large Language Models On-Policy Self-Distillation for Reasoning Compression

Reinforcement Learning via Self-Distillation Why Does Self-Distillation (Sometimes) Degrade the Reasoning Capability of LLMs? Learning beyond Teacher: Generalized On-Policy Distillation with Reward Extrapolation 总结来看，自蒸馏的核心可以总结为：

维持 on-policy同时间接引入更多信息

### On-Policy Distillation of Language Models: Learning from Self-Generated Mistakes，ICLR2024来自谷歌的一篇经典文章，核心是要求On-policy

![](../images/f73f0981a6b6c47d3cecf2e61440wjpg.jpg)

是否on-policy的区别在这。如果y是给定的，或者认为来自于teacher分布，因为优化的是学生模型的采样分布，所以属于off-policy。一个改进是，输出结果采用student分布的原始采样，基于这个结果给teacher模型计算分布P_t，这种指导信息是最有效的。 考虑到FKL和RKL，使用：

![](../images/649ba81d70eda8a0cd37d11e1440wjpg.jpg)

这里持保留态度，FKL和RKL本质都是希望分布重叠，没有本质区别，mean-seeking和mode-seeking依赖于高斯分布的假设，其实在LLM里并不存在，参考：

### Self-Distilled Reasoner: On-Policy Self-Distillation for Large Language Models, 2026/03

![](../images/75381a3b7b9333a50954aada1440wjpg.jpg)

做法不复杂。首先引入一个额外的LLM做采样，获得y*，作为额外的参考。 后面做自蒸馏的时候，teacher影子可以额外获得这个信息。student与teacher对齐即可。 核心在于1）引入额外信息 2）teacher模型与student是同一个模型，对齐的时候froze 教师模型训练的时候，讲额外信息硬编码到teacher的prompt之中，相当于同一个模型前向两遍，其中某一遍的信息更多，后面进行一次KL对齐拉近：

![](../images/f4985cc5f58620f5c8dbf59e1440wjpg.jpg)

相当于泄露一个做法，给了一个hint，但是不直接给，通过KL的形式间接给。 这也就是我为什么说这是“间接”引入更多信息。

### On-Policy Self-Distillation for Reasoning Compression，2026/03换了一个角度来叙事，从Efficient reasoning的角度来切入

![](../images/034dded137fe8b6f2da389fd1440wjpg.jpg)

意思是，给了更多信息以后，学生模型会学的更精简。 倒也合理，给了答案，总得会复现具体的做法和上面的是一样的。 不过泛化性肯定不行，因为是强烈的过拟合，类似于SFT了一下模型。后面的Why Does Self-Distillation (Sometimes) Degrade the Reasoning Capability of LLMs? 确实也在讨论这个问题图上AIME’25的分数掉了。很神奇，AIME24不掉，AIME25掉，二者题型是一致的。说明训练数据集和AIME24重合度高，更加验证泛化性的concern

思维链压缩用RL也可以做，参考：

### Reinforcement Learning via Self-Distillation, 2602这篇写作强很多，立意也不错。

写作来看，把引入额外信息，升华到 来自环境的更细粒度信息。 以往的一个0/1数值引入reward信息，有效信息只有1bit。相当于可以引入更细粒度的环境的反馈，这种反馈可以是信息量更丰富的文本，不局限于数字。这个意义是很大的。

![](../images/648174bb6558c8deaded5c901440wjpg.jpg)

想来也是，直接用rich feedback去训练，就得设计text-based reward如何执行运算，得定义规则。 这里相当于把feedback放到输入侧，同时通过在分身policy引入的形式来避免模型过度依赖这个信息。由此就和Self-OPD一拍即合。

![](../images/950f4e99c0828608a98c850c1440wjpg.jpg)

具体的做法不会很复杂，都是一样的：

![](../images/4350c617acc8a753eac066761440wjpg.jpg)

这里把 log teacher/student的正负，理解为teacher有更多信息的情况下，是否agree student的输出。

### Why Does Self-Distillation (Sometimes) Degrade the Reasoning Capability of LLMs? 2026/03有点意思的分析，引入了 epistemic verbalization 这个概念来作为指标，分析OPSD

epistemic verbalization可以简单理解为，不确定性的表达，如 emmm wait这种fork词意思是，OPSD间接引入更多信息以后，模型的探索性下降，反映在epistemic verbalization下降，倒是模型泛化性下降epistemic verbalization 本身也是同一个作者提出来的概念，也算是系列工作具体分析略过，和直觉是一致的

### Learning beyond Teacher: Generalized On-Policy Distillation with Reward Extrapolation，2026/02来自混元的文章，建模很精彩：

![](../images/013e4ab4e22243571c4fcefa1440wjpg.jpg)

等价变换以后，引入了一个ref模型，相当于OPD本身做的事情是：有一个任意的ref模型，同时做成了RL reward的形式，reward是teacher与ref的log概率差，KL的系数恒定为1 有了这个理解以后，可以发现这里的系数是1:1，真实的RL系数是1:β 所以这里引入了λ：

![](../images/f86a544a05cf60712fe5ba5f1440wjpg.jpg)

当然，写前面和写后面是一样的，没区别。（这一步相当于把OPD做了推广） 用类似于DPO的形式，把这个公式化简为一个等效KL散度，进一步求出解析解 （参考 DPO算法详解）：

![](../images/8b03cd72194a717782b506b61440wjpg.jpg)

原始的OPD相当于 λ=1，只有π*，也就是解为teacher分布 （倒也是好理解） 在G-OPD的视角下，λ取不同的值，相当于模型收敛到 π_ref 与 π_*的插值分布，可以是内插，也可以是外插

![](../images/bad8f77470ff385351b262831440wjpg.jpg)

换个视角来理解这件事，相当于一方面有靠近teacher分布的动力，一方面有远离ref分布的动力要想超过teacher，相当于靠近teacher的同时，额外加一个尽可能远离ref模型这个ref怎么选，最好就是选用RL前的基座模型整体看下来，自蒸馏是一个不错的引入额外信息的事情，同时在多子模型合并上也有特殊的优势。 送礼物还没有人送礼物，鼓励一下作者吧所属专栏 · 2026-06-25 15:59 更新

![](../images/d4702cf0530720wjpgsource172ae18b.jpg)

NLP论文大乱炖

![](../images/f847c9ef9c5ba1ljpgsource172ae18b.jpg)

Taki​

![](../images/f123616fb4ec09lpngsource32738c0c.jpg)

清华大学 电子信息硕士233 篇内容 · 10229 赞同取消订阅最热内容 ·将 MOE 塞到 LoRA: 一篇文章的诞生编辑于 2026-03-31 12:21・广东LLM（大型语言模型）考管综需要报班吗？先要看自己适合哪家辅导班，可能适合别人的不适合自己。我确实是认为报班考研相较于自学具有更高的成功率，管综考试涵盖数学、逻辑与写作三大板块，每个部分都有其独特的难点与挑战。...先要看自己适合哪家辅导班，可能适合别人的不适合自己。我确实是认为报班考研相较于自学具有更高的成功率，管综考试涵盖数学、逻辑与写作三大板块，每个部分都有其独特的难点与挑战。...

![](../images/6694db9f45aa96ddd60ca8778b02webp.jpg)

芝士奶盖​赞同 104​​6 条评论​175 ​1 ​分享​申请转载​​