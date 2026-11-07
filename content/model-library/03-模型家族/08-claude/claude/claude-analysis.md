---
title: "Claude 模型概览页: 一张选型表里的训练线索"
category: "模型库"
tags: ["Claude", "技术解析"]
published: true
excerpt: "这页只做一件事: 帮开发者在当前几款 Claude 模型里挑一款, 再告诉他下一步点哪里. 第 1 到 2 页是正文, 有一句家族介绍, 一段选型建议, 一张跨两页的规格表, Models API 的一句说明和三条 「擅长什么」 的定性描述."
---
# Claude 模型概览页: 一张选型表里的训练线索

> 本目录的源材料是 Claude Platform Docs 里 「Models overview」 一页的抓取 `claude.md` (5 页, 4 图), 属于产品文档. 页面没有架构, 参数量, 训练数据配比, 训练配方, 也没有一个评测分数; 4 张图都是导航卡片的线条图标. 对得上的写出处, 对不上的直接写 「本页没有」.

来源: 同目录 `claude.md` (页标记 `page 1 of 5` 到 `page 5 of 5`) 与 `claude.pdf`. 逐段对照译文和逐条疑问在 `claude-bi.md`. 两份文件对不上时以 PDF 为准, 源文件本身不改.

## 1. 材料与阵容

### 1.1. 材料性质: 一页选型文档

这页只做一件事: 帮开发者在当前几款 Claude 模型里挑一款, 再告诉他下一步点哪里. 第 1 到 2 页是正文, 有一句家族介绍, 一段选型建议, 一张跨两页的规格表, Models API 的一句说明和三条 「擅长什么」 的定性描述. 第 3 页是六张导航卡片 (入门, 快速上手, 选择模型, 价格, 模型弃用, 控制台), 第 4 到 5 页是站点页脚.

按 「一个模型由数据, 架构, 算法, 预训练, 后训练, 评测一起做出来」 的框架去对, 这页几乎每一面都是空的. 数据只剩一个 「可靠知识截止」 日期, 训练数据截止被外放到 Transparency Hub; 架构和预训练一个字没有; 后训练只间接露出两个结果, 就是 「Thinking」 和 「Default effort」 两行; 评测没有分数, 只有一句 「your evals」. 这页能核对的数字全在规格表里, 下文每一节都从表上的某一行出发, 再说它背后能对上哪些公开做法.

### 1.2. 阵容与定位: 三列看得清, 第四列被裁掉

规格表有四列. 前三列能完整读出: Claude Fable 5.1 「For demanding reasoning and long-horizon agentic work」, Claude Opus 5.5 「For long-running agentic coding and knowledge work」, Claude Sonnet 5 「The best combination of speed and intelligence」. API ID 分别是 `claude-fable-5-1`, `claude-opus-5-5`, `claude-sonnet-5`. 页面说当前所有模型都支持文本与图像输入, 文本输出, 多语言, 视觉和工具调用, 没有提到音频或视频. 图像输入意味着模型带视觉编码通路, 但编码器是什么, 图文怎样对齐, 本页没有; 视觉语言模型的一般做法可对照 [视觉语言模型](../../../../LargeLanguageModelGuide/8-多模态/8.2-视觉语言模型/8.2-视觉语言模型.md), 不能拿来推断 Claude 的实现.

第四列在截图右缘被裁掉了. md 把它的名字和 ID 写成与第三列一样的 「Claude Sonnet 5」 和 `claude-sonnet-5`, 对照 PDF 可以确认是转换错误: PDF 里第四列表头只剩 「Claud」, ID 折成 「clau」 与 「5-20」 两行. 这一列能读到的只有前缀和数字: 延迟 Faster, 价格 $1 / $5, 上下文 200K, 最大输出 64K, 思考 「Exten」, 默认 **effort** 「Not s」, 知识截止 「Feb 2」. 所以这页能确认身份的只有三款模型. 第四列思考一栏写的是 「Exten」 开头, 前三列是 「Adaptive」, 很可能是 「Extended」, 也就是表里同时挂着两代思考机制 (推测), 这一点第 2.2 节再说.

## 2. 价格与后训练机制

### 2.1. 价格结构: 固定 5 倍的输出溢价

四列价格有一个整齐的规律: 输出单价都是输入单价的 5 倍. Fable 5.1 为 $10 / $50, Opus 5.5 为 $4 / $20, Sonnet 5 为 $2 / $10, 第四列为 $1 / $5, 单位都是每百万 token. 相邻档之间的倍数是 2.5, 2, 2, 最贵和最便宜差 10 倍. 按表价算, 一次 100K 输入加 10K 输出的请求, 在 Opus 5.5 上是 0.1 × $4 + 0.01 × $20 = $0.6, 在 Fable 5.1 上是 0.1 × $10 + 0.01 × $50 = $1.5.

输出贵 5 倍这件事, 和第 2.2 节的思考机制连在一起才有分量. Anthropic 的公开文档一向把 **extended thinking** 产生的思考 token 按输出 token 计费; 如果这条规则延续到 **Adaptive thinking**, 那么 effort 每调高一档, 多出来的思考 token 都按 5 倍单价走. 这是依公开文档的推断, 本页没有写思考 token 怎么计费. 第 3 页 Pricing 卡片还说完整价格包括批处理折扣和 prompt 缓存费率, 两项本页都没给数字; 缓存类技术的一般背景见 [KV缓存与内存优化](../../../../LargeLanguageModelGuide/6-训练与推理优化/6.4-KV缓存与内存优化/6.4-KV缓存与内存优化.md), 它讲通用原理, 不能拿来推断 Claude 的计费方式.

### 2.2. Thinking 与 effort: 后训练做出来的 TestingTime 旋钮

表里和思考相关的有两行. 「Thinking」 一行, Fable 5.1 与 Opus 5.5 写 「Adaptive (always on)」, Sonnet 5 只写 「Adaptive」; 按字面理解, 前两款的思考不能关, Sonnet 5 可以. 「Default effort」 一行, Fable 5.1 和 Sonnet 5 是 high, Opus 5.5 是 medium. effort 决定推理时多花多少算力, 属于 **TestingTime** 的调节, 和部署前把模型做大的 Scaling 是两回事.

这两行是后训练的产物, 不是推理框架的开关. 公开资料能对上的一条线是: Claude 3.7 Sonnet 的系统卡写明 extended thinking 是用强化学习训出来的, 用户可以给一个思考 token 预算; 之后的代际把 「思考多少」 交给模型自己判断, 再用 effort 给一个粗粒度的偏好. 表里第四列的 「Exten」 与前三列的 「Adaptive」 正好对应这两代. 用 RL 训长推理的一般方法见 [推理与思考能力](../../../../LargeLanguageModelGuide/4-后训练/4.8-推理与Agent能力/4.8-推理与Agent能力.md), 可验证奖励的边界见 [RLVR的局限性与探索边界分析](../../../../LargeLanguageModelGuide/4-后训练/4.5-GRPO家族与RLVR/4.5.9-RLVR的局限性与探索边界/4.5.9-RLVR的局限性与探索边界.md). Claude 具体用的是 PPO 还是别的算法, 奖励怎么构造, 本页没有, Anthropic 的公开资料也没有.

两行放在一起还有一处不太直观: Opus 5.5 默认 effort 比 Sonnet 5 低一档, 延迟却标 Moderate, 慢于 Sonnet 5 的 Fast. 说明延迟档位主要由模型本身决定, 默认 effort 低并不会让大模型快过小模型. 页面只有 「Comparative latency」 四个定性档, 没说比较条件, 没列 effort 共有几档, 调高一档 token 用量涨多少也没有交代.

## 3. 上下文, 选型与边界

### 3.1. 上下文, 输出上限与两种知识截止

前三款的上下文窗口都是 1M tokens, 最大输出都是 128K tokens; 第四列按 PDF 是 200K 和 64K. Models API 会为每个模型返回 `max_input_tokens`, `max_tokens` 和一个 capabilities 对象, 适合在代码里动态读取上限, 不必把表里的数字写进配置. 表的行名叫 「Context window」, API 字段叫 「max_input_tokens」, 两者是否同一个范围, 输出是否占用 1M 的额度, 页面都没说明. 1M 上下文靠什么位置编码或注意力方案撑起来, 本页没有; 通用技术路线见 [长上下文与外推技术](../../../../LargeLanguageModelGuide/2-核心原理与架构/2.7-长上下文与外推技术/2.7-长上下文与外推技术.md).

知识截止一行, Fable 5.1 和 Opus 5.5 都是 Jun 2026, Sonnet 5 是 Jan 2026, 早五个月. 页面区分了两种截止: 表里的是 「Reliable knowledge cutoff」, 训练数据截止要去 Transparency Hub 查. 这是数据侧唯一露出的信息. 按 Anthropic 历代系统卡的写法, 训练数据截止指预训练语料抓取到哪一天, 可靠知识截止指模型对哪一天之前的事实答得稳; 后者通常早于前者, 因为临近截止的网页数量少, 模型见得不够多 (依系统卡惯例推断). 本页只给了后者. 语料来源和清洗方法见各代系统卡, 通用背景见 [预训练数据](../../../../LargeLanguageModelGuide/3-预训练/3.1-预训练数据/3.1-预训练数据.md).

### 3.2. 选型规则与 「your evals」

页面的建议分三步: 不确定时先用 Opus 5.5; 任务是高难度推理或长程 agent 工作时用 Fable 5.1; 在 Opus 5.5 上调高 effort 评测仍不达标, 也换 Fable 5.1. 第三条隐含一个顺序: 先在同一模型上加 TestingTime, 不够再换更贵的模型. Opus 5.5 默认是 medium, 往上还有空间, 这个顺序才讲得通. 换到 Fable 5.1 意味着单价涨 2.5 倍, 延迟从 Moderate 变成 Slower.

判据是 「your evals」, 也就是用户自己的评测. 本页不提供任何公开分数, Anthropic 把基准分和安全评测都放在各模型的系统卡里, 本库同级目录收有其中大部分. 怎样搭一个可信的评测, 可参考 [评测科学与证据](../../../../LargeLanguageModelGuide/5-评测-安全与治理/5.1-评测科学与证据/5.1-评测科学与证据.md); agent 类任务的评测口径见 [Benchmark与Eval](../../../../LargeLanguageModelGuide/13-Agent/13.5-Agent应用与治理/13.5.2-Benchmark与Eval/13.5.2-Benchmark与Eval.md). 页面另外两条建议也落在用户侧: 回答偏长就用 prompt 引导长度, 通用写法见 [Prompt工程](../../../../LargeLanguageModelGuide/7-LLM应用开发/7.1-Prompt工程/7.1-Prompt工程.md); 工具调用列为所有模型的共同能力, 背景见 [工具使用与MCP](../../../../LargeLanguageModelGuide/13-Agent/13.1-Agent核心组件/13.1.3-工具使用与MCP/13.1.3-工具使用与MCP.md).

### 3.3. 材料边界

这页能稳定回答的有: 三款可确认的当前模型及其定位, API ID, 相对延迟, 基础单价, 思考方式, 默认 effort, 上下文窗口, 最大输出和可靠知识截止; 选型的先后顺序; Models API 返回哪三类信息; 以及去哪里查价格, 迁移, 版本和弃用. 这些都能指回规格表或正文原句.

它回答不了的也很清楚: 任何一款模型的架构和参数量, 预训练语料的来源与配比, SFT, **RLHF** 或 **Constitutional AI** 在这几代里各占多少分量, 评测分数, effort 的档位与 token 开销, 上下文窗口与最大输出的关系, 思考 token 的计费, 其他云平台上的模型 ID, 以及第四列的真实型号. 逐条疑问写在 `claude-bi.md` 对应段落之后, 共 11 处, 都指回页面里真实出现的数字, 表格或措辞.
