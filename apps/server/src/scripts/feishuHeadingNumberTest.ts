import { autoNumberHeadings, HEADING_NUMBERED_RE, HEADING_DECIMAL_GLUED_RE, markdownToBlocks } from "../infra/feishuMarkdownToBlocks.js";
const numbered = (s: string) => HEADING_NUMBERED_RE.test(s) && !HEADING_DECIMAL_GLUED_RE.test(s);
console.log("probes:",
  "1. 问题=" + numbered("1. 问题"),
  "1.1. 改动=" + numbered("1.1. 改动"),
  "1.导论=" + numbered("1.导论"),
  "7.9B MoE=" + numbered("7.9B MoE"),
  "2.5B 模型=" + numbered("2.5B 模型"),
  "实验设置=" + numbered("实验设置"));

const cases: Array<[string, string]> = [
  ["无编号文档", `## 问题与已有做法\n\n### 标量形式\n\n## PowLU 的定义\n\n### 公式\n\n### 双支路`],
  ["作者已编号(带空格)", `## 1. 问题与证据\n\n### 1.1. 改动发生了`],
  ["作者粘连编号(无空格)", `## 1.导论\n\n### 1.1背景`],
  ["尺寸记号混入", `## 实验设置\n\n### 7.9B MoE, 600B token\n\n### FP8 训练与 loss spike\n\n## 参考文献`],
];
for (const [name, md] of cases) {
  const blocks = markdownToBlocks(md);
  autoNumberHeadings(blocks);
  const out = blocks.filter((b: any) => b.block_type >= 4 && b.block_type <= 11).map((b: any) => b[`heading${b.block_type - 2}`].elements[0].text_run.content);
  console.log(name, "→", JSON.stringify(out));
}
