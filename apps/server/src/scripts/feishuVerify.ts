import { loadRootEnv, getAppConfig } from "../infra/config.js";
import { prisma } from "../db.js";
import { feishuApi } from "../infra/feishuClient";
import fs from "node:fs";
import path from "node:path";

loadRootEnv();
const config = getAppConfig();
const state = JSON.parse(fs.readFileSync(path.join(config.dataDir, "feishu-sync-state.json"), "utf8"));

/** 递归收集空间全部节点 */
async function collectNodes(spaceId: string, parentNodeToken: string | undefined, depth: number, out: Array<{ title: string; parent: string; obj: string }>) {
  let pageToken: string | undefined;
  for (let i = 0; i < 50; i++) {
    const page = await feishuApi<{ items?: Array<{ node_token?: string; obj_token?: string; title?: string; has_child?: boolean }>; has_more?: boolean; page_token?: string }>(
      `/wiki/v2/spaces/${spaceId}/nodes`,
      { query: { parent_node_token: parentNodeToken ?? "", page_size: 50, page_token: pageToken }, useUserToken: true },
      prisma, config);
    for (const it of page.items ?? []) {
      out.push({ title: it.title ?? "?", parent: parentNodeToken ?? "<root>", obj: it.obj_token ?? "" });
      if (it.has_child && it.node_token && depth < 6) await collectNodes(spaceId, it.node_token, depth + 1, out);
    }
    if (!page.has_more || !page.page_token) break;
    pageToken = page.page_token;
  }
}

const gids = process.argv.slice(2).filter((a) => !a.startsWith("--"));
for (const gid of gids.length ? gids : ["RecursiveSelfImprovement", "ContinualLearning"]) {
  const g = state.gardens[gid];
  const nodes: Array<{ title: string; parent: string; obj: string }> = [];
  await collectNodes(g.spaceId, undefined, 0, nodes);
  // 重复检查：同一父节点下同标题
  const seen = new Map<string, number>();
  let dup = 0;
  for (const n of nodes) {
    const k = n.parent + "|" + n.title;
    seen.set(k, (seen.get(k) ?? 0) + 1);
    if (seen.get(k) === 2) { dup++; console.log(`[DUP] ${gid} parent=${n.parent} title=${n.title}`); }
  }
  console.log(`${gid}: remote nodes=${nodes.length}, dup siblings=${dup}`);
  // state 记录 vs 远端数量
  console.log(`  state nodes=${Object.keys(g.nodes).length}`);
}

// RSI 根文档抽查：表格列宽 + 图片块
const g = state.gardens["RecursiveSelfImprovement"];
const rootObj = g.nodes["_garden.md"].objToken;
const children = await feishuApi<{ items?: Array<{ block_type: number; block_id: string; table?: { property?: unknown }; image?: { token?: string } }>; has_more?: boolean }>(
  `/docx/v1/documents/${rootObj}/blocks/${rootObj}/children`,
  { query: { page_size: 500 }, useUserToken: true }, prisma, config);
const tables = (children.items ?? []).filter((b) => b.block_type === 31);
const images = (children.items ?? []).filter((b) => b.block_type === 27);
console.log(`RSI root: table blocks=${tables.length}, image blocks=${images.length}`);
if (tables[0]) {
  const t = await feishuApi<{ block?: { table?: { property?: unknown } } }>(
    `/docx/v1/documents/${rootObj}/blocks/${tables[0].block_id}`, { useUserToken: true }, prisma, config);
  console.log("table prop:", JSON.stringify(t.block?.table?.property));
}
for (const im of images.slice(0, 3)) console.log("image token:", im.image?.token ? "OK" : "EMPTY");

await prisma.$disconnect().catch(() => {});
