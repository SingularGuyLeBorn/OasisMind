/**
 * 清理飞书空间中不在本地同步状态里的孤儿节点(历史同步残留)。
 * 判定依据: 节点 node_token 不在 state.gardens[gid].nodes 的 nodeToken 集合中,
 * 且不是根节点。先 dry-run 打印, 加 --yes 才真正删除。
 *
 * npx tsx src/scripts/feishuPruneOrphans.ts <gardenId> [--yes]
 */
import { loadRootEnv, getAppConfig } from "../infra/config.js";
import { prisma } from "../db.js";
import { feishuApi } from "../infra/feishuClient.js";
import fs from "node:fs";
import path from "node:path";

loadRootEnv();
const config = getAppConfig();

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
/** [OM-FREEPLAY] 保守间隔，避开飞书频控 */
const GAP_MS = 100;

type WikiNode = {
  title?: string;
  node_token?: string;
  obj_token?: string;
  obj_type?: string;
  has_child?: boolean;
};

const gid = process.argv[2];
const doDelete = process.argv.includes("--yes");
if (!gid) {
  console.error("用法: feishuPruneOrphans <gardenId> [--yes]");
  process.exit(1);
}

const statePath = path.join(config.dataDir, "feishu-sync-state.json");
const state = JSON.parse(fs.readFileSync(statePath, "utf8"));
const g = state.gardens[gid];
if (!g) throw new Error(`state 中无 garden: ${gid}`);
const validTokens = new Set(
  Object.values(g.nodes as Record<string, { nodeToken: string }>).map((n) => n.nodeToken),
);
validTokens.add(g.rootNodeToken);

async function listChildren(spaceId: string, parent?: string): Promise<WikiNode[]> {
  const items: WikiNode[] = [];
  let pageToken = "";
  for (let i = 0; i < 40; i++) {
    await sleep(GAP_MS);
    const page = (await feishuApi(
      `/wiki/v2/spaces/${encodeURIComponent(spaceId)}/nodes`,
      {
        query: {
          parent_node_token: parent,
          page_size: 50,
          page_token: pageToken || undefined,
        },
        useUserToken: true,
      },
      prisma,
      config,
    )) as { items?: WikiNode[]; page_token?: string; has_more?: boolean };
    items.push(...(page.items ?? []));
    if (!page.has_more || !page.page_token) break;
    pageToken = page.page_token;
  }
  return items;
}

const orphans: WikiNode[] = [];
async function walk(spaceId: string, parent: string | undefined): Promise<void> {
  const children = await listChildren(spaceId, parent);
  for (const n of children) {
    if (n.node_token && validTokens.has(n.node_token)) {
      if (n.has_child) await walk(spaceId, n.node_token);
    } else {
      orphans.push(n);
      // 孤儿子树不递归: 整棵都是残留
    }
  }
}

await walk(g.spaceId, undefined);
console.log(`orphans=${orphans.length}`);
for (const n of orphans) console.log(` - ${n.title} [${n.node_token}]`);

if (doDelete && orphans.length) {
  let deleted = 0;
  let failed = 0;
  for (const n of orphans) {
    if (!n.obj_token) {
      failed++;
      console.warn("✗ 无 obj_token:", n.title);
      continue;
    }
    try {
      await sleep(GAP_MS);
      await feishuApi(
        `/drive/v1/files/${encodeURIComponent(n.obj_token)}?type=${n.obj_type ?? "docx"}`,
        { method: "DELETE", useUserToken: true },
        prisma,
        config,
      );
      deleted++;
      console.log("✓ deleted:", n.title);
    } catch (e: unknown) {
      failed++;
      console.warn("✗ failed:", n.title, String((e as Error)?.message ?? e).slice(0, 120));
    }
  }
  console.log(`done: deleted=${deleted} failed=${failed}`);
}
await prisma.$disconnect().catch(() => {});
