import { loadRootEnv, getAppConfig } from "../infra/config.js";
import { prisma } from "../db.js";
import { feishuApi } from "../infra/feishuClient";
import fs from "node:fs";
import path from "node:path";

loadRootEnv();
const config = getAppConfig();
const state = JSON.parse(fs.readFileSync(path.join(config.dataDir, "feishu-sync-state.json"), "utf8"));
const CONTENT_ROOT = path.resolve(process.cwd(), "../../content");

// 本地图片引用统计（markdown 图片语法，http 外链除外）
function countLocalImages(gardenId: string): { total: number; missing: number; refs: Array<{ rel: string; file: string; missing: boolean }> } {
  const refs: Array<{ rel: string; file: string; missing: boolean }> = [];
  const root = path.join(CONTENT_ROOT, gardenId);
  function walk(dir: string) {
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      const p = path.join(dir, e.name);
      if (e.isDirectory()) { walk(p); continue; }
      if (!e.name.endsWith(".md")) continue;
      const body = fs.readFileSync(p, "utf8");
      const re = /!\[[^\]]*\]\(([^)\s]+)[^)]*\)/g;
      let m;
      while ((m = re.exec(body))) {
        const url = m[1];
        if (/^https?:\/\//i.test(url)) continue;
        const abs = path.resolve(dir, decodeURIComponent(url));
        const missing = !fs.existsSync(abs);
        refs.push({ rel: path.relative(root, p), file: url, missing });
      }
    }
  }
  walk(root);
  return { total: refs.length, missing: refs.filter((r) => r.missing).length, refs };
}

// 远端每个 doc 的图片块统计
async function countRemoteImages(gardenId: string) {
  const g = state.gardens[gardenId];
  let blocks = 0, withToken = 0, empty = 0;
  const empties: string[] = [];
  for (const [relKey, node] of Object.entries(g.nodes) as Array<[string, { objToken: string }]>) {
    const obj = node.objToken;
    let pageToken: string | undefined;
    for (let i = 0; i < 10; i++) {
      const page = await feishuApi<{ items?: Array<{ block_type: number; image?: { token?: string } }>; has_more?: boolean; page_token?: string }>(
        `/docx/v1/documents/${obj}/blocks/${obj}/children`,
        { query: { page_size: 500, page_token: pageToken }, useUserToken: true }, prisma, config);
      for (const b of page.items ?? []) {
        if (b.block_type !== 27) continue;
        blocks++;
        if (b.image?.token) withToken++;
        else { empty++; empties.push(relKey); }
      }
      if (!page.has_more || !page.page_token) break;
      pageToken = page.page_token;
    }
  }
  return { blocks, withToken, empty, empties };
}

for (const gid of ["RecursiveSelfImprovement", "ContinualLearning"]) {
  const local = countLocalImages(gid);
  console.log(`[local] ${gid}: 图片引用=${local.total}, 本地缺文件=${local.missing}`);
  for (const r of local.refs.filter((x) => x.missing).slice(0, 10)) console.log(`   MISSING ${r.rel} -> ${r.file}`);
  const remote = await countRemoteImages(gid);
  console.log(`[remote] ${gid}: image blocks=${remote.blocks}, 有图=${remote.withToken}, 空块=${remote.empty}`);
  for (const e of remote.empties.slice(0, 10)) console.log(`   EMPTY ${e}`);
}

await prisma.$disconnect().catch(() => {});
