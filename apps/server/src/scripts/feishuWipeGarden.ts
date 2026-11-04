/**
 * 擦除某个 garden 的飞书同步产物：删光空间内节点 → 删空间 → 清 state 记录。
 * 用法: pnpm exec tsx src/scripts/feishuWipeGarden.ts -- <gardenId> [gardenId2 ...]
 */
import fs from "node:fs";
import path from "node:path";
import { loadRootEnv, getAppConfig } from "../infra/config.js";
import { prisma } from "../db.js";
import { feishuApi } from "../infra/feishuClient";

loadRootEnv();
const config = getAppConfig();
const STATE_PATH = path.join(config.dataDir, "feishu-sync-state.json");

const ids = process.argv.slice(2).filter((a) => !a.startsWith("--"));
const spaceArgsIdx = process.argv.indexOf("--space");
const spaceIdsDirect = spaceArgsIdx >= 0 ? process.argv.slice(spaceArgsIdx + 1).filter((a) => !a.startsWith("--")) : [];
if (!ids.length && !spaceIdsDirect.length) {
  console.error("用法: tsx src/scripts/feishuWipeGarden.ts <gardenId> [...] | --space <spaceId> [...]");
  process.exit(1);
}

const state = JSON.parse(fs.readFileSync(STATE_PATH, "utf8")) as {
  gardens: Record<string, { spaceId: string; rootNodeToken: string; nodes: Record<string, { objToken: string }> }>;
};

/** 递归枚举空间内全部节点的 objToken（从 API 拉真实树，不依赖本地 state） */
async function collectSpaceObjTokens(spaceId: string): Promise<string[]> {
  const out: string[] = [];
  async function walk(parentNodeToken: string | undefined) {
    let pageToken: string | undefined;
    for (let i = 0; i < 50; i++) {
      const page = await feishuApi<{
        items?: Array<{ node_token?: string; obj_token?: string; has_child?: boolean }>;
        has_more?: boolean;
        page_token?: string;
      }>(`/wiki/v2/spaces/${encodeURIComponent(spaceId)}/nodes`, {
        query: { parent_node_token: parentNodeToken ?? "", page_size: 50, page_token: pageToken },
        useUserToken: true,
      }, prisma, config);
      for (const it of page.items ?? []) {
        if (it.obj_token) out.push(it.obj_token);
        if (it.has_child && it.node_token) await walk(it.node_token);
      }
      if (!page.has_more || !page.page_token) break;
      pageToken = page.page_token;
    }
  }
  await walk(undefined);
  return [...new Set(out)];
}

async function wipeSpace(spaceId: string, label: string) {
  const objTokens = await collectSpaceObjTokens(spaceId);
  console.log(`[wipe] ${label} space=${spaceId} nodes=${objTokens.length}`);
  let fail = 0;
  for (const obj of objTokens) {
    try {
      await feishuApi(`/drive/v1/files/${encodeURIComponent(obj)}?type=docx`, { method: "DELETE", useUserToken: true }, prisma, config);
    } catch (e: any) {
      fail++;
      console.warn(`  删节点失败 ${obj}: ${String(e?.message ?? e).slice(0, 120)}`);
    }
  }
  try {
    await feishuApi(`/wiki/v2/spaces/${encodeURIComponent(spaceId)}`, { method: "DELETE", useUserToken: true }, prisma, config);
    console.log(`  space deleted`);
  } catch (e: any) {
    console.warn(`  删空间失败（可能需先清空回收站/有残留）: ${String(e?.message ?? e).slice(0, 150)}`);
  }
  return fail;
}

for (const spaceId of spaceIdsDirect) {
  await wipeSpace(spaceId, "direct");
  // 清掉 state 里指向该空间的 garden 记录
  for (const [gid, g] of Object.entries(state.gardens)) {
    if (g.spaceId === spaceId) {
      delete state.gardens[gid];
      console.log(`  state cleared for garden ${gid}`);
    }
  }
}

for (const id of ids) {
  const g = state.gardens[id];
  if (!g?.spaceId) {
    console.log(`[skip] ${id}: state 中无空间记录`);
    continue;
  }
  const objTokens = [...new Set(Object.values(g.nodes ?? {}).map((n) => n.objToken).filter(Boolean))];
  console.log(`[wipe] ${id} space=${g.spaceId} nodes=${objTokens.length}`);
  let fail = 0;
  for (const obj of objTokens) {
    try {
      await feishuApi(`/drive/v1/files/${encodeURIComponent(obj)}?type=docx`, { method: "DELETE", useUserToken: true }, prisma, config);
    } catch (e: any) {
      fail++;
      console.warn(`  删节点失败 ${obj}: ${String(e?.message ?? e).slice(0, 120)}`);
    }
  }
  try {
    await feishuApi(`/wiki/v2/spaces/${encodeURIComponent(g.spaceId)}`, { method: "DELETE", useUserToken: true }, prisma, config);
    console.log(`  space deleted`);
  } catch (e: any) {
    console.warn(`  删空间失败（可能需先清空回收站/有残留）: ${String(e?.message ?? e).slice(0, 150)}`);
  }
  delete state.gardens[id];
  console.log(`  state cleared (${fail} 个节点删除失败)`);
}

fs.writeFileSync(STATE_PATH, JSON.stringify(state, null, 2));
console.log("DONE");
await prisma.$disconnect().catch(() => {});
