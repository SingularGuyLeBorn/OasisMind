/**
 * 把本地知识库（content/ 下各 garden）同步到飞书 Wiki。
 *
 * 方向：本地 Markdown → 飞书（与 feishuExportWiki 的导出方向相反）。
 * 首次在飞书创建一个 Wiki 空间（或用 --space 指定已有空间），随后把每个
 * garden 的目录树镜像为 Wiki 节点树：garden → 一级节点，目录 → 同名节点
 * （有同名 .md 时以之为正文），叶子 .md → 子节点。正文经
 * feishuMarkdownToBlocks 转为 docx blocks 灌入。
 *
 * 幂等：状态落 data/feishu-sync-state.json（data/ 已 gitignore）。
 *       内容按 sha1 增量同步，重复运行只更新改过的文章；--full 强制全量刷新正文。
 *
 * 前置条件：
 *   1) .env 配 FEISHU_APP_ID / FEISHU_APP_SECRET（自建应用，需 wiki 相关读写权限）
 *   2) user_access_token：pnpm --filter @oasismind/server feishu:authorize（浏览器点一次同意）
 *
 * pnpm --filter @oasismind/server feishu:sync-gardens -- [--garden <id>]... [--space <spaceId>] [--full] [--dry-run] [--gap <ms>]
 */
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import matter from "gray-matter";
import { loadRootEnv, getAppConfig } from "../infra/config.js";
import { prisma } from "../db.js";
import { feishuApi, getUserAccessTokenStatus, feishuCreateWikiNode, feishuCreateDocChildren, markdownToDocxBlocks, stripTableCellContents, FEISHU_CHILDREN_BATCH_MAX } from "../infra/feishuClient.js";

loadRootEnv();
const config = getAppConfig();

const CONTENT_ROOT = path.resolve(process.cwd(), "../../content");
/** [OM-FREEPLAY] 保守间隔 + 频控退避，避免触发飞书 QPS 限制 */
const DEFAULT_GAP_MS = 200;
const STATE_PATH = path.join(config.dataDir, "feishu-sync-state.json");

type SyncNode = {
  nodeToken: string;
  objToken: string;
  hash: string;
};

type GardenState = {
  rootNodeToken: string;
  nodes: Record<string, SyncNode>;
};

type SyncState = {
  spaceId: string;
  gardens: Record<string, GardenState>;
};

type Args = {
  gardens: string[];
  space?: string;
  full: boolean;
  dryRun: boolean;
  gapMs: number;
};

function parseArgs(argv: string[]): Args {
  const rest = argv.slice(2);
  const args: Args = { gardens: [], full: false, dryRun: false, gapMs: DEFAULT_GAP_MS };
  for (let i = 0; i < rest.length; i++) {
    const a = rest[i] ?? "";
    if (a === "--garden") args.gardens.push(String(rest[++i] ?? ""));
    else if (a === "--space") args.space = String(rest[++i] ?? "");
    else if (a === "--full") args.full = true;
    else if (a === "--dry-run") args.dryRun = true;
    else if (a === "--gap") args.gapMs = Number(rest[++i]) || DEFAULT_GAP_MS;
    else if (a === "-h" || a === "--help") {
      console.log(
        "pnpm --filter @oasismind/server feishu:sync-gardens -- [--garden <id>]... [--space <spaceId>] [--full] [--dry-run] [--gap <ms>]",
      );
      process.exit(0);
    }
  }
  return args;
}

function sleep(ms: number): Promise<void> {
  return new Promise((r) => setTimeout(r, ms));
}

let gapMs = DEFAULT_GAP_MS;
async function api<T = unknown>(p: string, options: Parameters<typeof feishuApi>[1] = {}): Promise<T> {
  for (let attempt = 0; ; attempt++) {
    await sleep(gapMs);
    try {
      return await feishuApi<T>(p, options, prisma, config);
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      // 频控 / 限流类错误：指数退避重试
      if (attempt < 5 && /频控|频率|frequency|too many|rate limit|99991400|99991663/i.test(msg)) {
        const wait = 1500 * (attempt + 1);
        console.warn(`  频控退避 ${wait}ms: ${msg}`);
        await sleep(wait);
        continue;
      }
      throw e;
    }
  }
}

function loadState(): SyncState {
  try {
    return JSON.parse(fs.readFileSync(STATE_PATH, "utf8")) as SyncState;
  } catch {
    return { spaceId: "", gardens: {} };
  }
}

function saveState(state: SyncState): void {
  fs.mkdirSync(path.dirname(STATE_PATH), { recursive: true });
  fs.writeFileSync(STATE_PATH, JSON.stringify(state, null, 2), "utf8");
}

/** 数字前缀感知排序：1-章 < 2-章 < 10-章 */
function naturalName(a: string, b: string): number {
  const na = a.match(/^(\d+)/);
  const nb = b.match(/^(\d+)/);
  if (na && nb) {
    const d = Number(na[1]) - Number(nb[1]);
    if (d !== 0) return d;
  }
  return a.localeCompare(b, "zh-CN");
}

function listGardenIds(): string[] {
  return fs
    .readdirSync(CONTENT_ROOT, { withFileTypes: true })
    .filter((d) => d.isDirectory() && fs.existsSync(path.join(CONTENT_ROOT, d.name, "_garden.md")))
    .map((d) => d.name)
    .sort((a, b) => a.localeCompare(b, "zh-CN"));
}

/** 递归判断目录下（含子孙）是否存在任何 .md 文件 */
function hasMdRecursive(absDir: string): boolean {
  for (const e of fs.readdirSync(absDir, { withFileTypes: true })) {
    if (e.isFile() && e.name.endsWith(".md")) return true;
    if (e.isDirectory() && hasMdRecursive(path.join(absDir, e.name))) return true;
  }
  return false;
}

/** 读 md，剥离 frontmatter；返回 { title, body } */
function readMd(absPath: string): { title: string; body: string } {
  const raw = fs.readFileSync(absPath, "utf8");
  const parsed = matter(raw);
  const stem = path.basename(absPath, ".md");
  const fmTitle = parsed.data.title;
  const title = (typeof fmTitle === "string" && fmTitle.trim() ? fmTitle : stem).trim().slice(0, 90);
  return { title, body: parsed.content.trim() };
}

function sha1(s: string): string {
  return crypto.createHash("sha1").update(s).digest("hex");
}

type WikiNodeCreated = { node?: { node_token?: string; obj_token?: string } };

/** 在 wiki 空间创建节点，返回 { nodeToken, objToken } */
async function createNode(spaceId: string, title: string, parentNodeToken?: string): Promise<{ nodeToken: string; objToken: string }> {
  const res = await api<WikiNodeCreated>(`/wiki/v2/spaces/${encodeURIComponent(spaceId)}/nodes`, {
    method: "POST",
    body: {
      obj_type: "docx",
      node_type: "origin",
      title,
      ...(parentNodeToken ? { parent_node_token: parentNodeToken } : {}),
    },
    useUserToken: true,
  });
  const nodeToken = res.node?.node_token;
  const objToken = res.node?.obj_token;
  if (!nodeToken || !objToken) throw new Error(`创建节点失败: ${JSON.stringify(res).slice(0, 200)}`);
  return { nodeToken, objToken };
}

/** 清空文档已有子块（幂等重写正文用） */
async function clearDocChildren(objToken: string): Promise<void> {
  const rootId = objToken;
  let total = 0;
  let pageToken: string | undefined;
  for (let i = 0; i < 40; i++) {
    const page = await api<{ items?: unknown[]; page_token?: string; has_more?: boolean }>(
      `/docx/v1/documents/${encodeURIComponent(objToken)}/blocks/${encodeURIComponent(rootId)}/children`,
      { query: { page_size: 500, page_token: pageToken }, useUserToken: true },
    );
    total += page.items?.length ?? 0;
    if (!page.has_more || !page.page_token) break;
    pageToken = page.page_token;
  }
  while (total > 0) {
    const end = Math.min(total, 500);
    await api(`/docx/v1/documents/${encodeURIComponent(objToken)}/blocks/${encodeURIComponent(rootId)}/children/batch_delete`, {
      method: "DELETE",
      body: { start_index: 0, end_index: end },
      useUserToken: true,
    });
    total -= end;
  }
}

type CellContents = Array<Array<{ text_run?: { content?: string; text_element_style?: Record<string, unknown> }; equation?: { content?: string } }>>;
type TableBlock = {
  block_type: number;
  table?: { property?: { row_size?: number; column_size?: number } };
  _cell_contents?: CellContents;
  [k: string]: unknown;
};

function isNativeTable(b: unknown): b is TableBlock {
  const t = b as TableBlock;
  return t?.block_type === 31 && Array.isArray(t._cell_contents);
}

/** 飞书 link 只认绝对 URL；知识库内的相对链接（如 ./1-章/1-章.md）保留文字、剥掉链接样式，否则整批 1770006 */
const ABS_URL_RE = /^(https?:\/\/|mailto:)/i;
function sanitizeBlocks(blocks: unknown[]): void {
  for (const b of blocks as Array<Record<string, unknown>>) {
    for (const v of Object.values(b)) {
      const els = (v as { elements?: Array<Record<string, any>> })?.elements;
      if (!Array.isArray(els)) continue;
      for (const el of els) {
        const style = el?.text_run?.text_element_style;
        const url = style?.link?.url;
        if (typeof url === "string" && url && !ABS_URL_RE.test(url)) {
          delete style.link;
        }
      }
    }
  }
}

/** 原生表格多步回填：children 建空表壳 → 读单元格子块 → PATCH 每个 cell 的 text child */
async function fillTableCells(objToken: string, tableBlockId: string, cells: CellContents): Promise<void> {
  const cellRes = await api<{ items?: Array<{ block_id?: string; children?: string[] }>; has_more?: boolean; page_token?: string }>(
    `/docx/v1/documents/${encodeURIComponent(objToken)}/blocks/${encodeURIComponent(tableBlockId)}/children`,
    { query: { page_size: 500 }, useUserToken: true },
  );
  const cellBlocks = cellRes.items ?? [];
  for (let i = 0; i < cells.length && i < cellBlocks.length; i++) {
    const els = cells[i] ?? [];
    if (!els.length) continue;
    const textChildId = cellBlocks[i]?.children?.[0];
    if (!textChildId) continue;
    await api(`/docx/v1/documents/${encodeURIComponent(objToken)}/blocks/${encodeURIComponent(textChildId)}`, {
      method: "PATCH",
      body: { update_text_elements: { elements: els } },
      useUserToken: true,
    });
  }
}

/** 把 markdown 正文灌入 docx（先清后写，分块 50；原生表格走多步回填） */
async function fillDoc(objToken: string, body: string): Promise<number> {
  const blocks = markdownToDocxBlocks(body) as unknown[];
  if (!blocks.length) return 0;
  sanitizeBlocks(blocks);
  await clearDocChildren(objToken);
  for (let i = 0; i < blocks.length; i += FEISHU_CHILDREN_BATCH_MAX) {
    const chunk = blocks.slice(i, i + FEISHU_CHILDREN_BATCH_MAX);
    // 表格块只提交空壳（children API 拒 _cell_contents），正文稍后回填
    const payload = chunk.map((b) => (isNativeTable(b) ? stripTableCellContents(b as never) : b));
    const res = (await feishuCreateDocChildren(objToken, payload, undefined, prisma, config)) as { children?: string[] };
    const createdIds = res?.children ?? [];
    for (let j = 0; j < chunk.length; j++) {
      const b = chunk[j]!;
      if (isNativeTable(b) && createdIds[j]) {
        await fillTableCells(objToken, createdIds[j]!, b._cell_contents ?? []);
      }
    }
  }
  return blocks.length;
}

/** 同步单篇文章 / 单个目录首页；返回节点记录 */
async function syncOne(
  spaceId: string,
  g: GardenState,
  relKey: string,
  title: string,
  body: string,
  parentNodeToken: string | undefined,
  opts: { dryRun: boolean; full: boolean },
): Promise<SyncNode | null> {
  const hash = sha1(body);
  const existing = g.nodes[relKey];
  if (existing && existing.hash === hash && !opts.full) return existing;

  if (opts.dryRun) {
    console.log(`  [dry] ${relKey} -> ${title} (${body.length} chars)`);
    return existing ?? { nodeToken: "<dry>", objToken: "<dry>", hash };
  }

  let nodeToken = existing?.nodeToken;
  let objToken = existing?.objToken;
  if (!nodeToken || !objToken) {
    const created = await createNode(spaceId, title, parentNodeToken);
    nodeToken = created.nodeToken;
    objToken = created.objToken;
  }
  const blocks = await fillDoc(objToken, body);
  g.nodes[relKey] = { nodeToken, objToken, hash };
  console.log(`  ✓ ${relKey} blocks=${blocks}${existing ? " (updated)" : ""}`);
  // 每个节点落盘：前台 300s 超时被杀最多只丢当前这一个节点，重跑按 hash 跳过已完成
  if (checkpointState) saveState(checkpointState);
  return g.nodes[relKey];
}

let checkpointState: SyncState | null = null;

/** 递归同步一个目录为节点子树 */
async function syncDir(
  spaceId: string,
  g: GardenState,
  absDir: string,
  relBase: string,
  parentNodeToken: string | undefined,
  opts: { dryRun: boolean; full: boolean },
): Promise<void> {
  const entries = fs.readdirSync(absDir, { withFileTypes: true });
  // images/ 等纯资源目录：没有任何 .md，不建节点
  const dirs = entries
    .filter((e) => e.isDirectory())
    .map((e) => e.name)
    .filter((d) => hasMdRecursive(path.join(absDir, d)))
    .sort(naturalName);
  const files = entries
    .filter((e) => e.isFile() && e.name.endsWith(".md") && e.name !== "_garden.md")
    .map((e) => e.name)
    .sort(naturalName);

  for (const d of dirs) {
    const absChild = path.join(absDir, d);
    const indexMd = path.join(absChild, `${d}.md`);
    const relKey = relBase ? `${relBase}/${d}` : d;
    const { title, body } = fs.existsSync(indexMd)
      ? readMd(indexMd)
      : { title: d.slice(0, 90), body: "" };
    const node = await syncOne(spaceId, g, relKey, title, body, parentNodeToken, opts);
    if (node) await syncDir(spaceId, g, absChild, relKey, node.nodeToken, opts);
  }
  for (const f of files) {
    // 目录同名首页已在目录分支处理
    if (path.basename(f, ".md") === path.basename(absDir)) continue;
    const absFile = path.join(absDir, f);
    const relKey = relBase ? `${relBase}/${f}` : f;
    const { title, body } = readMd(absFile);
    await syncOne(spaceId, g, relKey, title, body, parentNodeToken, opts);
  }
}

async function ensureSpace(state: SyncState, args: Args): Promise<string> {
  if (args.space) return args.space;
  if (state.spaceId) return state.spaceId;
  if (args.dryRun) return "<dry-space>";
  const res = await api<{ space?: { space_id?: string } }>("/wiki/v2/spaces", {
    method: "POST",
    body: { name: "OasisMind 知识库", description: "由见微 OasisMind 本地知识库自动同步" },
    useUserToken: true,
  });
  const spaceId = res.space?.space_id;
  if (!spaceId) throw new Error(`创建知识空间失败: ${JSON.stringify(res).slice(0, 200)}`);
  return spaceId;
}

const args = parseArgs(process.argv);
gapMs = args.gapMs;

try {
  // 前置：应用凭证 + 用户授权（dry-run 只数节点，不需要凭据）
  if (!args.dryRun) {
    const status = await getUserAccessTokenStatus(prisma, config);
    if (!status.exists) {
      console.error(
        "未配置飞书授权。步骤：\n" +
          "  1) .env 填 FEISHU_APP_ID / FEISHU_APP_SECRET（自建应用，开 wiki:wiki、docx:document 读写权限）\n" +
          "  2) pnpm --filter @oasismind/server feishu:authorize（浏览器点一次同意）\n" +
          "  3) 重跑本命令",
      );
      process.exit(1);
    }
    if (!status.valid) console.warn("warn: user_access_token 临近过期，脚本会尝试自动刷新；失败请重跑 feishu:authorize");
  }

  const gardenIds = args.gardens.length ? args.gardens : listGardenIds();
  const missing = gardenIds.filter((id) => !fs.existsSync(path.join(CONTENT_ROOT, id, "_garden.md")));
  if (missing.length) throw new Error(`garden 不存在: ${missing.join(", ")}`);

  const state = loadState();
  checkpointState = state;
  const spaceId = await ensureSpace(state, args);
  state.spaceId = spaceId;
  if (!args.dryRun) saveState(state); // 空间 id 落盘，崩溃重跑不再重复建空间
  console.log(`space=${spaceId} gardens=${gardenIds.length} dryRun=${args.dryRun} full=${args.full}`);

  let created = 0, updated = 0, skipped = 0, images = 0;
  for (const gardenId of gardenIds) {
    const g = (state.gardens[gardenId] ??= { rootNodeToken: "", nodes: {} });
    const gardenDir = path.join(CONTENT_ROOT, gardenId);
    const { title, body } = readMd(path.join(gardenDir, "_garden.md"));
    images += (body.match(/!\[/g) ?? []).length;

    if (!g.rootNodeToken && !args.dryRun) {
      const node = await createNode(spaceId, title);
      g.rootNodeToken = node.nodeToken;
      g.nodes["_garden.md"] = { ...node, hash: sha1(body) };
      await fillDoc(node.objToken, body);
      created++;
      console.log(`[garden] ${gardenId} -> ${title} (root created)`);
    } else {
      const existing = g.nodes["_garden.md"];
      if (existing && existing.hash === sha1(body) && !args.full) {
        skipped++;
        console.log(`[garden] ${gardenId} -> ${title} (unchanged)`);
      } else if (args.dryRun) {
        console.log(`[garden] ${gardenId} -> ${title} (dry)`);
      } else {
        await fillDoc(existing.objToken, body);
        existing.hash = sha1(body);
        updated++;
        console.log(`[garden] ${gardenId} -> ${title} (updated)`);
      }
    }
    const before = Object.keys(g.nodes).length;
    await syncDir(spaceId, g, gardenDir, "", g.rootNodeToken || undefined, {
      dryRun: args.dryRun,
      full: args.full,
    });
    if (!args.dryRun) {
      saveState(state);
      console.log(`[garden] ${gardenId} nodes=${Object.keys(g.nodes).length} (was ${before})`);
    }
  }

  // 统计
  console.log("\nDONE");
  console.log(`space: ${spaceId}  state: ${STATE_PATH}`);
  if (!args.dryRun) {
    for (const [id, g] of Object.entries(state.gardens)) {
      console.log(`  ${id}: ${Object.keys(g.nodes).length} nodes`);
    }
  }
  console.log(`created=${created} updated=${updated} skipped=${skipped} images(未上传,仅文本占位)=${images}`);
} catch (e) {
  console.error(e instanceof Error ? e.message : e);
  process.exitCode = 1;
} finally {
  await prisma.$disconnect().catch(() => undefined);
}
