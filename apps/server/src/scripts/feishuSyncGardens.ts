/**
 * 把本地知识库（content/ 下各 garden）同步到飞书 Wiki。
 *
 * 方向：本地 Markdown → 飞书（与 feishuExportWiki 的导出方向相反）。
 * 结构：**每个 garden 一个独立的飞书知识空间**（空间名 = garden 标题），
 * 空间内把目录树镜像为 Wiki 节点树：目录 → 同名节点（有同名 .md 以之为正文），
 * 叶子 .md → 子节点。章节编号按数值排序（1.2 在 1.11 前）。
 *
 * 正文：feishuMarkdownToBlocks 转 docx blocks 灌入。
 * - 相对链接 / 坏 URL（含空格）剥链接样式保留文字（飞书只认绝对 URL，否则整批报错）
 * - >9 行的 GFM 表在转换前拆成多段 ≤9 行的表（飞书单表硬限 9 行），每段重复表头
 * - 本地图片 ![alt](path) 上传到飞书后替换为真实图片块（外部 URL 图片保留原文）
 *
 * 幂等：状态落 data/feishu-sync-state.json（data/ 已 gitignore）。
 *       内容按 sha1 增量同步，重复运行只更新改过的文章；--full 强制全量刷新正文。
 *       每节点落盘，前台 300s 超时被杀可断点续传。
 *
 * 前置条件：
 *   1) .env 配 FEISHU_APP_ID / FEISHU_APP_SECRET（自建应用，需 wiki 相关读写权限）
 *   2) user_access_token：pnpm --filter @oasismind/server feishu:authorize（浏览器点一次同意）
 *
 * pnpm --filter @oasismind/server feishu:sync-gardens -- [--garden <id>]... [--full] [--dry-run] [--gap <ms>]
 */
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import matter from "gray-matter";
import { loadRootEnv, getAppConfig } from "../infra/config.js";
import { prisma } from "../db.js";
import {
  feishuApi,
  getUserAccessTokenStatus,
  getUserAccessToken,
  feishuCreateDocChildren,
  feishuUpdateDocTitle,
  markdownToDocxBlocks,
  stripTableCellContents,
  FEISHU_CHILDREN_BATCH_MAX,
} from "../infra/feishuClient.js";
import { autoNumberHeadings } from "../infra/feishuMarkdownToBlocks.js";

loadRootEnv();
const config = getAppConfig();

const CONTENT_ROOT = path.resolve(process.cwd(), "../../content");
/** [OM-FREEPLAY] 保守间隔 + 频控退避，避开飞书 QPS 限制 */
const DEFAULT_GAP_MS = 150;
const STATE_PATH = path.join(config.dataDir, "feishu-sync-state.json");
/** 飞书单表硬限：行数 ≤9（实测 10 行即 1770001），列数 ≤9 */
const FEISHU_TABLE_MAX_ROWS = 9;
const FEISHU_TABLE_MAX_COLS = 9;

type SyncNode = {
  nodeToken: string;
  objToken: string;
  hash: string;
};

type GardenState = {
  spaceId: string;
  rootNodeToken: string;
  nodes: Record<string, SyncNode>;
};

type SyncState = {
  gardens: Record<string, GardenState>;
};

type Args = {
  gardens: string[];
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
    else if (a === "--full") args.full = true;
    else if (a === "--dry-run") args.dryRun = true;
    else if (a === "--gap") args.gapMs = Number(rest[++i]) || DEFAULT_GAP_MS;
    else if (a === "-h" || a === "--help") {
      console.log(
        "pnpm --filter @oasismind/server feishu:sync-gardens -- [--garden <id>]... [--full] [--dry-run] [--gap <ms>]",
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
/** 小请求（表格单元格回填等 N 次顺序调用）用更小的间隔，整体提速；触发频控仍由 withRetry 退避兜住 */
let fastGapMs = 30;
/** 频控 / 限流退避重试；token 彻底失效（refresh 被消费/过期）不在此重试，直接报错引导重新授权 */
/** 单次调用超时: fetch 无内置超时, 对端静默挂起曾让整轮同步卡死数小时; 超时按可重试错误处理 */
const CALL_TIMEOUT_MS = 90_000;
async function withRetry<T>(fn: () => Promise<T>, label: string): Promise<T> {
  for (let attempt = 0; ; attempt++) {
    await sleep(gapMs);
    try {
      return await Promise.race([
        fn(),
        new Promise<never>((_, reject) =>
          setTimeout(() => reject(new Error(`${label} 调用超过 ${CALL_TIMEOUT_MS}ms 无响应`)), CALL_TIMEOUT_MS),
        ),
      ]);
    } catch (e) {
      const msg = e instanceof Error ? e.message : String(e);
      if (/已过期且无法自动刷新/.test(msg)) {
        throw new Error(`${msg}\n\n→ 请重新授权：pnpm --filter @oasismind/server feishu:authorize（浏览器点一次同意）`);
      }
      // 频控(99991400/99991663) + 网络瞬断给足重试；1770001/1770006 是负载本身不合法，重试无意义，交上层拆批定位
      const isGateway = /gateway|code=2200|Service Unavailable|Internal Server Error/i.test(msg);
      const isTransient = /频控|频率|frequency|too many|rate limit|99991400|99991663|无响应|fetch failed|ECONNRESET|ETIMEDOUT|ENOTFOUND|EAI_AGAIN|ECONNREFUSED|socket hang up/i.test(msg);
      const budget = isGateway ? 2 : 12;
      if (attempt < budget && (isGateway || isTransient)) {
        const wait = Math.min(2000 * (attempt + 1), 30_000);
        console.warn(`  [${label}] 退避 ${wait}ms: ${msg.slice(0, 80)}`);
        await sleep(wait);
        continue;
      }
      throw e;
    }
  }
}
async function api<T = unknown>(p: string, options: Parameters<typeof feishuApi>[1] = {}): Promise<T> {
  return withRetry(() => feishuApi<T>(p, options, prisma, config), "api");
}
/** 小请求通道：仅换间隔，重试逻辑同 api() */
async function apiFast<T = unknown>(p: string, options: Parameters<typeof feishuApi>[1] = {}): Promise<T> {
  const saved = gapMs;
  gapMs = fastGapMs;
  try {
    return await withRetry(() => feishuApi<T>(p, options, prisma, config), "apiFast");
  } finally {
    gapMs = saved;
  }
}

function loadState(): SyncState {
  try {
    return JSON.parse(fs.readFileSync(STATE_PATH, "utf8")) as SyncState;
  } catch {
    return { gardens: {} };
  }
}

function saveState(state: SyncState): void {
  fs.mkdirSync(path.dirname(STATE_PATH), { recursive: true });
  fs.writeFileSync(STATE_PATH, JSON.stringify(state, null, 2), "utf8");
}

/** 编号感知排序：1.2 < 1.11 < 2.1；按数字段逐段比较，再按中文排序 */
function naturalName(a: string, b: string): number {
  const seg = (s: string): number[] | null => {
    const m = s.match(/^\d+(\.\d+)*/);
    return m ? m[0].split(".").map(Number) : null;
  };
  const sa = seg(a);
  const sb = seg(b);
  if (sa && sb) {
    for (let i = 0; i < Math.max(sa.length, sb.length); i++) {
      const d = (sa[i] ?? 0) - (sb[i] ?? 0);
      if (d !== 0) return d;
    }
  } else if (sa) return -1;
  else if (sb) return 1;
  return a.localeCompare(b, "zh-CN");
}

function listGardenIds(): string[] {
  return fs
    .readdirSync(CONTENT_ROOT, { withFileTypes: true })
    .filter((d) => d.isDirectory() && fs.existsSync(path.join(CONTENT_ROOT, d.name, "_garden.md")))
    .map((d) => d.name)
    .sort((a, b) => a.localeCompare(b, "zh-CN"));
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

/** 内容哈希加盐：转换行为（编号注入/表格拆分等）变化时 bump 强制全量刷新 */
const CONTENT_HASH_PREFIX = "v4|";
function contentHash(body: string): string {
  return sha1(CONTENT_HASH_PREFIX + body);
}

/** 递归判断目录下（含子孙）是否存在任何 .md 文件 */
function hasMdRecursive(absDir: string): boolean {
  for (const e of fs.readdirSync(absDir, { withFileTypes: true })) {
    if (e.isFile() && e.name.endsWith(".md")) return true;
    if (e.isDirectory() && hasMdRecursive(path.join(absDir, e.name))) return true;
  }
  return false;
}

/* ── 正文预处理：大表格拆分 + 图片占位 ───────────────────────── */

const IMAGE_LINE_RE = /^!\[([^\]]*)\]\(([^)\s]+)\)\s*$/;
const IMG_MARKER = (i: number) => `OMIMGPLACEHOLDER${i}OM`;
const IMG_MARKER_RE = /^OMIMGPLACEHOLDER(\d+)OM$/;

type LocalImage = { alt: string; absPath: string };

/**
 * 预处理 markdown：
 * 1) >9 行的 GFM 表拆成多段 ≤9 行的表（每段重复表头），绕开飞书单表 9 行硬限
 * 2) >9 列的 GFM 表按列拆成多段 ≤9 列的表（每段重复第 1 列作标签列），绕开 9 列硬限；行列同时超限则两个维度都拆
 * 3) 独立成行的本地图片 ![alt](path) 换成占位行，稍后上传后替换为图片块
 */
function splitRowCells(line: string): string[] {
  let content = line.trim();
  if (content.startsWith("|")) content = content.slice(1);
  if (content.endsWith("|") && !content.endsWith("\\|")) content = content.slice(0, -1);
  const cells: string[] = [];
  let current = "";
  let i = 0;
  while (i < content.length) {
    const ch = content[i]!;
    if (ch === "\\" && content[i + 1] === "|") {
      current += "|";
      i += 2;
      continue;
    }
    if (ch === "$") {
      const isBlock = content[i + 1] === "$";
      const endMarker = isBlock ? "$$" : "$";
      const step = isBlock ? 2 : 1;
      current += content.slice(i, i + step);
      i += step;
      const end = content.indexOf(endMarker, i);
      if (end === -1) {
        current += content.slice(i);
        i = content.length;
      } else {
        current += content.slice(i, end + step);
        i = end + step;
      }
      continue;
    }
    if (ch === "|") {
      cells.push(current.trim());
      current = "";
      i++;
      continue;
    }
    current += ch;
    i++;
  }
  cells.push(current.trim());
  return cells;
}

function preprocessBody(body: string, mdDir: string): { text: string; images: LocalImage[] } {
  const lines = body.split("\n");
  const out: string[] = [];
  const images: LocalImage[] = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i]!;

    // GFM 表：当前行含 |，下一行是分隔行
    if (line.includes("|") && i + 1 < lines.length && /^\s*\|?[\s:|-]+\|?\s*$/.test(lines[i + 1]!) && lines[i + 1]!.includes("-")) {
      const tableLines = [line, lines[i + 1]!];
      i += 2;
      while (i < lines.length && lines[i]!.includes("|") && lines[i]!.trim() !== "") {
        tableLines.push(lines[i]!);
        i++;
      }
      const colCount = tableLines[0]!.split("|").length - 2;
      const dataRows = tableLines.length - 2;
      if (colCount > 0 && (dataRows + 1 > FEISHU_TABLE_MAX_ROWS || colCount > FEISHU_TABLE_MAX_COLS)) {
        // 拆列：第 1 列作标签列重复出现，每组最多再带 8 列
        const rows = tableLines.map(splitRowCells);
        const colGroups: number[][] = [];
        if (colCount > FEISHU_TABLE_MAX_COLS) {
          for (let c = 1; c < colCount; c += FEISHU_TABLE_MAX_COLS - 1) {
            colGroups.push([0, ...Array.from({ length: Math.min(FEISHU_TABLE_MAX_COLS - 1, colCount - c) }, (_, k) => c + k)]);
          }
        } else {
          colGroups.push(Array.from({ length: colCount }, (_, k) => k));
        }
        for (const group of colGroups) {
          const seg = rows.map((r) => `| ${group.map((idx) => r[idx] ?? "").join(" | ")} |`);
          // 行数仍可能超限（仅当未拆列时才可能走到这），按行续拆
          if (dataRows + 1 > FEISHU_TABLE_MAX_ROWS) {
            for (let start = 2; start < seg.length; start += FEISHU_TABLE_MAX_ROWS - 1) {
              out.push(seg[0]!, seg[1]!, ...seg.slice(start, start + FEISHU_TABLE_MAX_ROWS - 1));
              out.push(""); // 段间空行
            }
          } else {
            out.push(...seg);
            out.push("");
          }
        }
        continue;
      }
      out.push(...tableLines);
      continue;
    }

    // 独立成行的本地图片 → 占位行
    const imgMatch = line.match(IMAGE_LINE_RE);
    if (imgMatch && !/^https?:\/\//i.test(imgMatch[2]!)) {
      const abs = path.resolve(mdDir, decodeURIComponent(imgMatch[2]!));
      const inContent = abs.startsWith(CONTENT_ROOT + path.sep);
      if (inContent && fs.existsSync(abs) && fs.statSync(abs).isFile()) {
        images.push({ alt: imgMatch[1]!, absPath: abs });
        out.push(IMG_MARKER(images.length - 1));
        i++;
        continue;
      }
    }

    out.push(line);
    i++;
  }
  return { text: out.join("\n"), images };
}

/* ── 块级工具 ───────────────────────── */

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

/** 飞书 link 只认合法绝对 URL；相对链接、含空格的坏 URL（PDF 抽取常见）都剥样式保留文字，否则整批 1770006 / 1770001 */
function isValidLinkUrl(url: string): boolean {
  if (!/^(https?:\/\/|mailto:)/i.test(url)) return false;
  // 非法百分号编码（如 %_resolved）：WHATWG 解析能过但飞书校验拒绝，整批 schema mismatch
  if (/%(?![0-9A-Fa-f]{2})/.test(url)) return false;
  // 编码控制字符（%00–%1F、%7F，如 minicpm 链接里的 %0A 换行）：探针实证飞书同样 1770006，且长度阶梯 100–420 全过，与长度无关
  if (/%(0[0-9A-Fa-f]|1[0-9A-Fa-f]|7[Ff])/.test(url)) return false;
  try {
    // eslint-disable-next-line no-new
    new URL(url);
    return true;
  } catch {
    return false;
  }
}

function sanitizeEls(els: Array<Record<string, any>> | undefined): void {
  if (!Array.isArray(els)) return;
  for (const el of els) {
    const style = el?.text_run?.text_element_style;
    const url = style?.link?.url;
    if (typeof url === "string" && url && !isValidLinkUrl(url)) {
      delete style.link;
    }
  }
}
function sanitizeBlocks(blocks: unknown[]): void {
  for (const b of blocks as Array<Record<string, unknown>>) {
    for (const [k, v] of Object.entries(b)) {
      if (k === "_cell_contents") {
        for (const cell of (v as CellContents) ?? []) sanitizeEls(cell as Array<Record<string, any>>);
        continue;
      }
      sanitizeEls((v as { elements?: Array<Record<string, any>> })?.elements);
    }
  }
}

/** 原生表格多步回填：children 建空表壳 → 读单元格子块 → batch_update 批量灌格（实测可用，81 格从 81 次串行 PATCH 降到 2 次批量） */
async function fillTableCells(objToken: string, tableBlockId: string, cells: CellContents): Promise<void> {
  const cellRes = await api<{ items?: Array<{ block_id?: string; children?: string[] }>; has_more?: boolean; page_token?: string }>(
    `/docx/v1/documents/${encodeURIComponent(objToken)}/blocks/${encodeURIComponent(tableBlockId)}/children`,
    { query: { page_size: 500 }, useUserToken: true },
  );
  const cellBlocks = cellRes.items ?? [];
  const requests: Array<Record<string, unknown>> = [];
  for (let i = 0; i < cells.length && i < cellBlocks.length; i++) {
    const els = cells[i] ?? [];
    if (!els.length) continue;
    const textChildId = cellBlocks[i]?.children?.[0];
    if (!textChildId) continue;
    // 注：单元格内对齐 API 不支持（update_text_style 报 99992402），纯公式单元格维持默认左对齐
    requests.push({
      block_id: textChildId,
      update_text_elements: { elements: els },
    });
  }
  for (let i = 0; i < requests.length; i += 50) {
    await apiFast(`/docx/v1/documents/${encodeURIComponent(objToken)}/blocks/batch_update`, {
      method: "PATCH",
      body: { requests: requests.slice(i, i + 50) },
      useUserToken: true,
    });
  }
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

/** 飞书插图三步走：children 先建空 image 块 → 上传素材（parent_node=图片块 id）→ PATCH replace_image 回填 */
async function uploadImageToBlock(imageBlockId: string, absPath: string): Promise<string | null> {
  const buf = fs.readFileSync(absPath);
  const token = await getUserAccessToken(prisma, config);
  if (!token) throw new Error("无 user_access_token");
  const form = new FormData();
  form.append("file_name", path.basename(absPath));
  form.append("parent_type", "docx_image");
  form.append("parent_node", imageBlockId);
  form.append("size", String(buf.length));
  form.append("file", new Blob([buf]));
  const res = await fetch("https://open.feishu.cn/open-apis/drive/v1/medias/upload_all", {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
    body: form,
  });
  const data = (await res.json()) as { code?: number; msg?: string; data?: { file_token?: string } };
  if (data.code !== 0 || !data.data?.file_token) {
    console.warn(`  图片上传失败 ${path.basename(absPath)}: ${data.msg ?? res.status}`);
    return null;
  }
  return data.data.file_token;
}

/** 找出占位块并标注 __imgIdx（原处改写为空 image 块前的准备） */
function annotateImageMarkers(blocks: unknown[]): void {
  for (const b of blocks as Array<Record<string, any>>) {
    if (b.block_type !== 2) continue;
    const els = b.text?.elements;
    if (!Array.isArray(els) || els.length !== 1) continue;
    const content: string | undefined = els[0]?.text_run?.content;
    if (typeof content !== "string") continue;
    const m = content.trim().match(IMG_MARKER_RE);
    if (m) (b as any).__imgIdx = Number(m[1]);
  }
}

/** 把 markdown 正文灌入 docx（先清后写，分块 50；原生表格与图片走多步回填） */
/** 单批 children 创建：网关错误按对半拆批递归（大批次dense文本会触发飞书后端 2200，拆小即过）；
 * 返回 children 数组顺序与 payload 一致，供图片/表格回填对齐 */
async function createChildrenChunk(
  objToken: string,
  payload: unknown[],
  label: string,
): Promise<{ children?: Array<string | { block_id?: string }> }> {
  try {
    return (await withRetry(
      () => feishuCreateDocChildren(objToken, payload, undefined, prisma, config),
      label,
    )) as { children?: Array<string | { block_id?: string }> };
  } catch (e) {
    const msg = e instanceof Error ? e.message : String(e);
    // 网关/负载类错误对半拆批：大批次打不动后端时拆小即过；schema 错误拆到单块可定位毒块
    const splittable = /gateway|code=2200|Service Unavailable|Internal Server Error|1770006|1770001|schema mismatch/i.test(msg);
    if (payload.length > 1 && splittable) {
      const mid = Math.ceil(payload.length / 2);
      console.warn(`  [${label}] 拆批 ${payload.length} -> ${mid}+${payload.length - mid}: ${msg.slice(0, 60)}`);
      const a = await createChildrenChunk(objToken, payload.slice(0, mid), `${label}a`);
      const b = await createChildrenChunk(objToken, payload.slice(mid), `${label}b`);
      return { children: [...(a.children ?? []), ...(b.children ?? [])] };
    }
    // 单块仍失败：带上块内容摘要，便于事后定位转换器缺陷
    if (payload.length === 1) {
      throw new Error(`${msg} | 毒块: ${JSON.stringify(payload[0]).slice(0, 200)}`);
    }
    throw e;
  }
}

async function fillDoc(objToken: string, body: string, mdDir: string): Promise<number> {
  const { text, images } = preprocessBody(body, mdDir);
  const blocks = markdownToDocxBlocks(text) as unknown[];
  if (!blocks.length && !images.length) return 0;
  sanitizeBlocks(blocks);
  autoNumberHeadings(blocks);
  annotateImageMarkers(blocks);

  await clearDocChildren(objToken);
  for (let i = 0; i < blocks.length; i += FEISHU_CHILDREN_BATCH_MAX) {
    const chunk = blocks.slice(i, i + FEISHU_CHILDREN_BATCH_MAX);
    // 表格块只提交空壳（children API 拒 _cell_contents）；图片占位提交空 image 块
    const payload = chunk.map((b) => {
      const imgIdx = (b as any).__imgIdx as number | undefined;
      if (imgIdx !== undefined) return { block_type: 27, image: {} };
      if (!isNativeTable(b)) return b;
      // 实测 column_width 创建时可写（读取回显 [200,300,100]），保留以控制列宽
      return stripTableCellContents(b as never) as Record<string, unknown>;
    });
    const res = await createChildrenChunk(objToken, payload, `children#${i}`);
    // children 返回的是创建后的块对象数组，取 block_id
    const createdIds = (res?.children ?? [])
      .map((c) => (typeof c === "string" ? c : c?.block_id))
      .filter((x): x is string => Boolean(x));
    for (let j = 0; j < chunk.length; j++) {
      const b = chunk[j]!;
      const imgIdx = (b as any).__imgIdx as number | undefined;
      if (imgIdx !== undefined && createdIds[j]) {
        // 插图三步走后两步：上传 + replace_image
        const img = images[imgIdx];
        if (img) {
          let fileToken: string | null = null;
          try {
            fileToken = await withRetry(() => uploadImageToBlock(createdIds[j]!, img.absPath), "upload");
          } catch {
            fileToken = null;
          }
          if (fileToken) {
            await api(`/docx/v1/documents/${encodeURIComponent(objToken)}/blocks/${encodeURIComponent(createdIds[j]!)}`, {
              method: "PATCH",
              body: { replace_image: { token: fileToken } },
              useUserToken: true,
            });
          }
        }
        continue;
      }
      if (isNativeTable(b) && createdIds[j]) {
        await fillTableCells(objToken, createdIds[j]!, b._cell_contents ?? []);
      }
    }
  }
  return blocks.length;
}

/* ── Wiki 节点操作 ───────────────────────── */

/** 在 wiki 空间创建节点，返回 { nodeToken, objToken } */
async function createNode(spaceId: string, title: string, parentNodeToken?: string): Promise<{ nodeToken: string; objToken: string }> {
  const res = await api<{ node?: { node_token?: string; obj_token?: string } }>(
    `/wiki/v2/spaces/${encodeURIComponent(spaceId)}/nodes`,
    {
      method: "POST",
      body: {
        obj_type: "docx",
        node_type: "origin",
        title,
        ...(parentNodeToken ? { parent_node_token: parentNodeToken } : {}),
      },
      useUserToken: true,
    },
  );
  const nodeToken = res.node?.node_token;
  const objToken = res.node?.obj_token;
  if (!nodeToken || !objToken) throw new Error(`创建节点失败: ${JSON.stringify(res).slice(0, 200)}`);
  return { nodeToken, objToken };
}

/** 每个 garden 独立一个飞书知识空间（空间名 = garden 标题） */
async function ensureGardenSpace(g: GardenState, title: string, dryRun: boolean): Promise<string> {
  if (g.spaceId) return g.spaceId;
  if (dryRun) return "<dry-space>";
  const res = await api<{ space?: { space_id?: string } }>("/wiki/v2/spaces", {
    method: "POST",
    body: { name: title },
    useUserToken: true,
  });
  const spaceId = res.space?.space_id;
  if (!spaceId) throw new Error(`创建知识空间失败: ${JSON.stringify(res).slice(0, 200)}`);
  g.spaceId = spaceId;
  return spaceId;
}

let checkpointState: SyncState | null = null;
/** 本轮灌正文失败的文档清单，收尾统一报告 */
const failures: string[] = [];

/** 同步单篇文章 / 单个目录首页；返回节点记录。
 *  remotePool：父节点下远端已有子节点（按标题匹配），本地 state 缺失时优先收养，避免重跑/中断造成重复节点 */
async function syncOne(
  spaceId: string,
  g: GardenState,
  relKey: string,
  absMd: string | null,
  title: string,
  parentNodeToken: string | undefined,
  opts: { dryRun: boolean; full: boolean },
  remotePool?: Map<string, Array<{ nodeToken: string; objToken: string }>>,
): Promise<SyncNode | null> {
  const body = absMd ? readMd(absMd).body : "";
  const hash = contentHash(body);
  const existing = g.nodes[relKey];

  // 标题对齐（根治「建节点后标题永不更新」）：remotePool 带回了远端子节点标题，
  // 与本地 frontmatter 标题不一致时直接改文档标题（wiki 节点标题跟随文档标题）。
  // 必须在 hash 早退之前做，否则内容未变时旧标题永远修不过来。
  if (existing && remotePool && !opts.dryRun) {
    for (const [remoteTitle, nodes] of remotePool) {
      if (!nodes.some((n) => n.nodeToken === existing.nodeToken)) continue;
      if (remoteTitle !== title) {
        try {
          await feishuUpdateDocTitle(existing.objToken, title, prisma, config);
          console.log(`  ✎ ${relKey} 标题: ${remoteTitle} -> ${title}`);
        } catch (e) {
          // 改标题失败不阻塞正文同步
          console.warn(`  ! ${relKey} 改标题失败: ${e instanceof Error ? e.message : String(e)}`.slice(0, 140));
        }
      }
      break;
    }
  }

  if (existing && existing.hash === hash && !opts.full) return existing;

  if (opts.dryRun) {
    console.log(`  [dry] ${relKey} -> ${title} (${body.length} chars)`);
    return existing ?? { nodeToken: "<dry>", objToken: "<dry>", hash };
  }

  let nodeToken = existing?.nodeToken;
  let objToken = existing?.objToken;
  let adopted = false;
  if (!nodeToken || !objToken) {
    // 收养远端同标题孤儿节点（上次中断在 createNode 之后、落盘之前留下的）
    const remote = remotePool?.get(title)?.shift();
    if (remote) {
      nodeToken = remote.nodeToken;
      objToken = remote.objToken;
      adopted = true;
    }
  }
  try {
    if (!nodeToken || !objToken) {
      const created = await createNode(spaceId, title, parentNodeToken);
      nodeToken = created.nodeToken;
      objToken = created.objToken;
    }
  } catch (e) {
    throw new Error(`建节点失败 ${relKey}（title=${title}）: ${e instanceof Error ? e.message : String(e)}`);
  }
  try {
    const mdDir = absMd ? path.dirname(absMd) : CONTENT_ROOT;
    const blocks = await fillDoc(objToken, body, mdDir);
    g.nodes[relKey] = { nodeToken, objToken, hash };
    console.log(`  ✓ ${relKey} blocks=${blocks}${existing ? " (updated)" : adopted ? " (adopted)" : ""}`);
    // 每个节点落盘：前台 300s 超时被杀最多只丢当前这一个节点，重跑按 hash 跳过已完成
    if (checkpointState) saveState(checkpointState);
    return g.nodes[relKey];
  } catch (e) {
    // 失败隔离：单篇毒文档不得拖死整轮长跑；不落盘 → 下轮按 hash 差异自动重灌
    const msg = e instanceof Error ? e.message : String(e);
    failures.push(`${relKey}: ${msg.slice(0, 120)}`);
    console.error(`  ✗ ${relKey}: ${msg.slice(0, 120)}（跳过，下轮自动重试）`);
    return { nodeToken, objToken, hash: "" };
  }
}

/** 列出某父节点下的远端 wiki 子节点（分页全取），按标题分组成池 */
async function listRemoteChildren(spaceId: string, parentNodeToken: string | undefined): Promise<Map<string, Array<{ nodeToken: string; objToken: string }>>> {
  const map = new Map<string, Array<{ nodeToken: string; objToken: string }>>();
  let pageToken: string | undefined;
  for (let i = 0; i < 20; i++) {
    const page = await api<{
      items?: Array<{ node_token?: string; obj_token?: string; title?: string }>;
      has_more?: boolean;
      page_token?: string;
    }>(`/wiki/v2/spaces/${encodeURIComponent(spaceId)}/nodes`, {
      query: { parent_node_token: parentNodeToken ?? "", page_size: 50, page_token: pageToken },
      useUserToken: true,
    });
    for (const it of page.items ?? []) {
      if (!it.node_token || !it.obj_token) continue;
      const t = it.title ?? "";
      if (!map.has(t)) map.set(t, []);
      map.get(t)!.push({ nodeToken: it.node_token, objToken: it.obj_token });
    }
    if (!page.has_more || !page.page_token) break;
    pageToken = page.page_token;
  }
  return map;
}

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

  const remotePool = opts.dryRun
    ? undefined
    : await listRemoteChildren(spaceId, parentNodeToken);

  for (const d of dirs) {
    const absChild = path.join(absDir, d);
    const indexMd = path.join(absChild, `${d}.md`);
    const relKey = relBase ? `${relBase}/${d}` : d;
    const title = fs.existsSync(indexMd) ? readMd(indexMd).title : d.slice(0, 90);
    const node = await syncOne(spaceId, g, relKey, fs.existsSync(indexMd) ? indexMd : null, title, parentNodeToken, opts, remotePool);
    if (node) await syncDir(spaceId, g, absChild, relKey, node.nodeToken, opts);
  }
  for (const f of files) {
    // 目录同名首页已在目录分支处理
    if (path.basename(f, ".md") === path.basename(absDir)) continue;
    const absFile = path.join(absDir, f);
    const relKey = relBase ? `${relBase}/${f}` : f;
    await syncOne(spaceId, g, relKey, absFile, readMd(absFile).title, parentNodeToken, opts, remotePool);
  }
}

const args = parseArgs(process.argv);
gapMs = args.gapMs;

// 并发锁：Windows 上前台超时会留下孤儿进程继续写 state，必须拒掉并发实例
const LOCK_PATH = path.join(config.dataDir, "feishu-sync.lock");
function acquireLock(): void {
  try {
    if (fs.existsSync(LOCK_PATH)) {
      const pid = Number(fs.readFileSync(LOCK_PATH, "utf8").trim());
      let alive = false;
      if (Number.isFinite(pid) && pid > 0) {
        try {
          process.kill(pid, 0);
          alive = true;
        } catch {
          alive = false;
        }
      }
      if (alive) {
        console.error(`已有同步进程在跑（PID ${pid}）。请先确认它没有残留：\n  powershell: Get-Process node | ? { \$_.Path } \n或等待其结束后再跑。`);
        process.exit(1);
      }
      console.warn(`warn: 发现残留锁（PID ${pid} 已死），自动接管`);
    }
    fs.writeFileSync(LOCK_PATH, String(process.pid));
  } catch (e) {
    console.warn(`warn: 锁文件不可用（${e instanceof Error ? e.message : e}），继续但请确认无并发实例`);
  }
}
function releaseLock(): void {
  try {
    if (fs.existsSync(LOCK_PATH) && fs.readFileSync(LOCK_PATH, "utf8").trim() === String(process.pid)) {
      fs.unlinkSync(LOCK_PATH);
    }
  } catch {
    /* ignore */
  }
}

try {
  acquireLock();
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
  console.log(`gardens=${gardenIds.length} dryRun=${args.dryRun} full=${args.full}`);

  for (const gardenId of gardenIds) {
    const g = (state.gardens[gardenId] ??= { spaceId: "", rootNodeToken: "", nodes: {} });
    const gardenDir = path.join(CONTENT_ROOT, gardenId);
    const { title, body } = readMd(path.join(gardenDir, "_garden.md"));

    const spaceId = await ensureGardenSpace(g, title, args.dryRun);
    if (!args.dryRun) saveState(state); // 空间 id 落盘，崩溃重跑不再重复建空间
    console.log(`[garden] ${gardenId} space=${spaceId} -> ${title}`);

    if (!g.rootNodeToken && !args.dryRun) {
      const node = await createNode(spaceId, title);
      g.rootNodeToken = node.nodeToken;
      g.nodes["_garden.md"] = { ...node, hash: contentHash(body) };
      await fillDoc(node.objToken, body, gardenDir);
      saveState(state); // 根节点落盘，避免重跑重复建根
      console.log(`  root created`);
    } else {
      const existing = g.nodes["_garden.md"];
      if (existing && existing.hash === contentHash(body) && !args.full) {
        console.log(`  root unchanged`);
      } else if (args.dryRun) {
        console.log(`  [dry] root`);
      } else {
        await fillDoc(existing.objToken, body, gardenDir);
        existing.hash = contentHash(body);
        saveState(state);
        console.log(`  root updated`);
      }
    }
    await syncDir(spaceId, g, gardenDir, "", g.rootNodeToken || undefined, {
      dryRun: args.dryRun,
      full: args.full,
    });
    if (!args.dryRun) {
      saveState(state);
      console.log(`[garden] ${gardenId} nodes=${Object.keys(g.nodes).length}`);
    }
  }

  // 统计
  console.log("\nDONE");
  console.log(`state: ${STATE_PATH}`);
  if (!args.dryRun) {
    for (const [id, g] of Object.entries(state.gardens)) {
      console.log(`  ${id}: space=${g.spaceId} nodes=${Object.keys(g.nodes).length}`);
    }
  }
  if (failures.length) {
    console.log(`\n失败 ${failures.length} 篇（未落盘，下轮自动重试）:`);
    for (const f of failures) console.log(`  - ${f}`);
  }
} catch (e) {
  console.error(e instanceof Error ? e.message : e);
  process.exitCode = 1;
} finally {
  releaseLock();
  await prisma.$disconnect().catch(() => undefined);
}
