/**
 * 扫描所有已同步花园的飞书目录树, 报告疑似 slug 标题(如 "1.1-bolmo", 无 "·" 分隔符)。
 * npx tsx src/scripts/feishuAuditTitles.ts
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
const GAP_MS = 80;

type WikiNode = { title?: string; node_token?: string; has_child?: boolean };

async function listChildren(spaceId: string, parent?: string): Promise<WikiNode[]> {
  const items: WikiNode[] = [];
  let pageToken = "";
  for (let i = 0; i < 40; i++) {
    await sleep(GAP_MS);
    const page = (await feishuApi(
      `/wiki/v2/spaces/${encodeURIComponent(spaceId)}/nodes`,
      {
        query: { parent_node_token: parent, page_size: 50, page_token: pageToken || undefined },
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

// slug 特征: 形如 1.2-xxx 或 01-xxx (数字编号+连字符), 且不含 "·"
const SLUG_RE = /^\d+(?:\.\d+)*-\S/;

async function walk(spaceId: string, parent: string | undefined, bad: string[]): Promise<void> {
  const children = await listChildren(spaceId, parent);
  for (const n of children) {
    const t = n.title ?? "";
    if (SLUG_RE.test(t) && !t.includes("·")) bad.push(t);
    if (n.has_child && n.node_token) await walk(spaceId, n.node_token, bad);
  }
}

const statePath = path.join(config.dataDir, "feishu-sync-state.json");
const state = JSON.parse(fs.readFileSync(statePath, "utf8"));
for (const [gid, g] of Object.entries(state.gardens) as [string, { spaceId: string }][]) {
  const bad: string[] = [];
  try {
    await walk(g.spaceId, undefined, bad);
  } catch (e) {
    console.log(`${gid}: 扫描失败 ${String((e as Error)?.message ?? e).slice(0, 80)}`);
    continue;
  }
  console.log(`${gid}: slug标题=${bad.length}${bad.length ? "  " + bad.slice(0, 4).join(" | ") : ""}`);
}
await prisma.$disconnect().catch(() => {});
