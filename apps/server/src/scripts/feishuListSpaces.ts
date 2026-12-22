import { loadRootEnv, getAppConfig } from "../infra/config.js";
import { prisma } from "../db.js";
import { feishuApi } from "../infra/feishuClient";

loadRootEnv();
const config = getAppConfig();

let pageToken: string | undefined;
do {
  const page = await feishuApi<{ has_more?: boolean; page_token?: string; items?: Array<{ space_id?: string; name?: string }> }>(
    "/wiki/v2/spaces",
    { query: { page_size: 50, page_token: pageToken }, useUserToken: true },
    prisma, config,
  );
  for (const it of page.items ?? []) console.log(it.space_id, it.name);
  pageToken = page.has_more ? page.page_token : undefined;
} while (pageToken);

await prisma.$disconnect().catch(() => {});
