/** 清理本地已删除但远端残留的节点（OLMo 重构产生的 32 个孤儿） */
import { loadRootEnv, getAppConfig } from "../infra/config.js";
import { prisma } from "../db.js";
import { feishuApi } from "../infra/feishuClient";
import fs from "node:fs";
import path from "node:path";

loadRootEnv();
const config = getAppConfig();
const statePath = path.join(config.dataDir, "feishu-sync-state.json");
const state = JSON.parse(fs.readFileSync(statePath, "utf8"));

const gid = process.argv[2];
const staleKeys = process.argv.slice(3);
const g = state.gardens[gid];
if (!g || !staleKeys.length) { console.error("用法: feishuPruneStale <gardenId> <staleKey...>"); process.exit(1); }

let deleted = 0, failed = 0;
for (const key of staleKeys) {
  const node = g.nodes[key];
  if (!node) { console.log("state 中无此 key:", key); continue; }
  try {
    await feishuApi(`/drive/v1/files/${encodeURIComponent(node.objToken)}?type=docx`, { method: "DELETE", useUserToken: true }, prisma, config);
    delete g.nodes[key];
    deleted++;
    console.log("✓ deleted:", key);
  } catch (e: any) {
    failed++;
    console.warn("✗ failed:", key, String(e?.message ?? e).slice(0, 100));
  }
}
fs.writeFileSync(statePath, JSON.stringify(state, null, 2));
console.log(`done: deleted=${deleted} failed=${failed}`);
await prisma.$disconnect().catch(() => {});
