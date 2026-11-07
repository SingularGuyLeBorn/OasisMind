/**
 * 列出指定飞书知识空间的节点树(标题 + 层级), 用于核对目录结构。
 * npx tsx src/scripts/feishuListTree.ts <spaceId>
 */
import { loadRootEnv, getAppConfig } from "../infra/config.js";
import { prisma } from "../db.js";
import { feishuApi } from "../infra/feishuClient.js";

loadRootEnv();
const config = getAppConfig();

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
/** [OM-FREEPLAY] 保守间隔，避开飞书频控 */
const GAP_MS = 80;

type WikiNode = {
  title?: string;
  node_token?: string;
  has_child?: boolean;
};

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

async function walk(spaceId: string, parent: string | undefined, depth: number): Promise<void> {
  const children = await listChildren(spaceId, parent);
  for (const n of children) {
    console.log(`${"  ".repeat(depth)}${n.title ?? "(无标题)"}`);
    if (n.has_child && n.node_token) await walk(spaceId, n.node_token, depth + 1);
  }
}

const spaceId = process.argv[2];
if (!spaceId) throw new Error("usage: feishuListTree <spaceId>");
await walk(spaceId, undefined, 0);
