/**
 * goal 模式批量同步：按固定顺序串行推多个 garden 到飞书。
 * 单进程内无前台超时限制；任一 garden 失败/中断会以同一命令重试（脚本是幂等断点续传）。
 * 用法（后台）:
 *   node src/scripts/feishuSyncAll.mjs
 * 进度: data/feishu-sync-all.log + data/feishu-sync-state.json
 */
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const serverDir = path.resolve(here, "..", "..");
const dataDir = path.resolve(serverDir, "../../data");
fs.mkdirSync(dataDir, { recursive: true });
const logFd = fs.openSync(path.join(dataDir, "feishu-sync-all.log"), "a");
const log = (msg) => fs.writeSync(logFd, `[${new Date().toISOString()}] ${msg}\n`);

/** 推送顺序（2026-11-04 两轮）：13 库完成后追加剩余 5 库 */
const GARDENS = [
  "RecursiveSelfImprovement",
  "ContinualLearning",
  "LargeLanguageModelGuide",
  "SparseAttention",
  "ClassicPapers",
  "StanfordCS336",
  "ReinforcementLearning",
  "LLMInfrastructure",
  "DiffusionLanguageModels",
  "DeepSeek",
  "RetrievalAugmentedGeneration",
  "MultiAgentSystems",
  "LongHorizonTask",
  "Agent",
  "OLMo",
  "OnPolicyDistillation",
  "LargeLanguageModelInterview",
  "DeepSeekV41Flash",
];
const MAX_ATTEMPTS = 60;
const RETRY_DELAY_MS = 30_000;
const TSX_CLI = path.join(serverDir, "node_modules", "tsx", "dist", "cli.mjs");

function sleep(ms) {
  Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
}

log(`sync-all start: ${GARDENS.join(", ")}`);
for (let attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
  log(`attempt ${attempt}/${MAX_ATTEMPTS}`);
  const r = spawnSync(
    process.execPath,
    [TSX_CLI, "src/scripts/feishuSyncGardens.ts", "--", ...GARDENS.flatMap((g) => ["--garden", g])],
    { cwd: serverDir, stdio: ["ignore", logFd, logFd], env: process.env },
  );
  if (r.status === 0) {
    log("ALL DONE");
    process.exit(0);
  }
  log(`exit code ${r.status ?? `signal ${r.signal}`}, ${RETRY_DELAY_MS / 1000}s 后重试同一命令`);
  sleep(RETRY_DELAY_MS);
}
log("达到最大重试次数，放弃");
process.exit(1);
