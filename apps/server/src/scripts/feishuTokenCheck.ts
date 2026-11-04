import { loadRootEnv, getAppConfig } from "../infra/config.js";
import { prisma } from "../db.js";
import { feishuApi } from "../infra/feishuClient";

loadRootEnv();
const config = getAppConfig();

try {
  const r = await feishuApi("/wiki/v2/spaces?page_size=1", {}, prisma, config);
  console.log("TOKEN_OK", JSON.stringify(r).slice(0, 300));
} catch (e: any) {
  console.log("TOKEN_FAIL", String(e?.message ?? e).slice(0, 400));
} finally {
  await prisma.$disconnect().catch(() => {});
}
