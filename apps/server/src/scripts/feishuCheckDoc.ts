import { loadRootEnv, getAppConfig } from "../infra/config.js";
import { prisma } from "../db.js";
import { feishuApi } from "../infra/feishuClient";
import fs from "node:fs";
import path from "node:path";

loadRootEnv();
const config = getAppConfig();
const state = JSON.parse(fs.readFileSync(path.join(config.dataDir, "feishu-sync-state.json"), "utf8"));
const g = state.gardens.LargeLanguageModelGuide;

for (const key of process.argv.slice(2)) {
  const node = g.nodes[key];
  if (!node) { console.log("NOT FOUND", key); continue; }
  const obj = node.objToken;
  const page = await feishuApi<{ items?: Array<{ block_type: number }>; has_more?: boolean }>(
    `/docx/v1/documents/${obj}/blocks/${obj}/children`,
    { query: { page_size: 500 }, useUserToken: true }, prisma, config);
  const items = page.items ?? [];
  const tables = items.filter((b) => b.block_type === 31).length;
  const texts = items.filter((b) => b.block_type === 2).length;
  console.log(`${key}: blocks=${items.length}, 表格=${tables}, 文本=${texts}`);
}
await prisma.$disconnect().catch(() => {});
