import { loadRootEnv, getAppConfig } from "../infra/config.js";
import { prisma } from "../db.js";
import { feishuApi } from "../infra/feishuClient";
import fs from "node:fs";
import path from "node:path";

loadRootEnv();
const config = getAppConfig();
const state = JSON.parse(fs.readFileSync(path.join(config.dataDir, "feishu-sync-state.json"), "utf8"));
const [gid, ...keys] = process.argv.slice(2);
const g = state.gardens[gid];

for (const key of keys) {
  const node = g.nodes[key];
  if (!node) { console.log("NOT FOUND", key); continue; }
  const obj = node.objToken;
  const page = await feishuApi<{ items?: Array<Record<string, any>>; has_more?: boolean }>(
    `/docx/v1/documents/${obj}/blocks/${obj}/children`,
    { query: { page_size: 500 }, useUserToken: true }, prisma, config);
  for (const b of page.items ?? []) {
    const bt = b.block_type;
    if (typeof bt !== "number" || bt < 3 || bt > 11) continue;
    const data = b[`heading${bt - 2}`];
    const text = (data?.elements ?? []).map((e: any) => e?.text_run?.content ?? "").join("");
    console.log(`h${bt - 2}: ${text.slice(0, 60)}`);
  }
}
await prisma.$disconnect().catch(() => {});
