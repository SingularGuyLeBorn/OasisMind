/** CLI：pnpm --filter @oasismind/server exec tsx src/scripts/feishu-authorize.ts [-- --scope "<自定义 scope>"] */
import { loadRootEnv } from "../infra/config.js";
import { authorizeUserViaBrowser, FEISHU_DEFAULT_OAUTH_SCOPES } from "../infra/external/larkTokenManager.js";

loadRootEnv();

// --scope 覆盖默认申请范围：只开通过部分权限的应用传窄 scope（如知识库同步只需 wiki + docx + drive + offline_access）
const scopeIdx = process.argv.indexOf("--scope");
const scope = scopeIdx > 0 ? process.argv[scopeIdx + 1] : FEISHU_DEFAULT_OAUTH_SCOPES;

const result = await authorizeUserViaBrowser({ timeoutSec: 180, scope });
console.log(JSON.stringify(result, null, 2));
process.exit(result.success ? 0 : 1);
