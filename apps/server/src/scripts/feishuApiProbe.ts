import { loadRootEnv, getAppConfig } from "../infra/config.js";
import { prisma } from "../db.js";
import { feishuApi, feishuCreateDocChildren } from "../infra/feishuClient";

loadRootEnv();
const config = getAppConfig();
const SPACE = "7703962640036433150"; // RSI 空间，临时测完即删

async function main() {
  const node = await feishuApi<{ node?: { node_token?: string; obj_token?: string } }>(
    `/wiki/v2/spaces/${SPACE}/nodes`,
    { method: "POST", body: { obj_type: "docx", node_type: "origin", title: "__tmp_batch_probe" }, useUserToken: true },
    prisma, config);
  const obj = node.node!.obj_token!;
  console.log("tmp obj:", obj);

  const res = await feishuCreateDocChildren(obj, [{
    block_type: 31,
    table: { property: { row_size: 2, column_size: 2, column_width: [150, 150] } },
  }], undefined, prisma, config);
  const tableId = (res as { children?: Array<{ block_id?: string }> }).children?.[0]?.block_id!;
  const cells = await feishuApi<{ items?: Array<{ block_id: string; children?: string[] }> }>(
    `/docx/v1/documents/${obj}/blocks/${tableId}/children`, { useUserToken: true }, prisma, config);
  const reqs = cells.items!.map((c, i) => ({
    block_id: c.children![0],
    update_text_elements: { elements: [{ text_run: { content: `批量填充${i}` } }] },
  }));
  try {
    await feishuApi(`/docx/v1/documents/${obj}/blocks/batch_update`, {
      method: "PATCH",
      body: { requests: reqs },
      useUserToken: true,
    }, prisma, config);
    console.log("BATCH_OK");
    // 读回验证
    const got = await feishuApi<{ items?: Array<{ block_id: string; children?: string[] }> }>(
      `/docx/v1/documents/${obj}/blocks/${tableId}/children`, { useUserToken: true }, prisma, config);
    for (const c of got.items ?? []) {
      const t = await feishuApi<{ block?: { text?: { elements?: Array<{ text_run?: { content?: string } }> } } }>(
        `/docx/v1/documents/${obj}/blocks/${c.children![0]}`, { useUserToken: true }, prisma, config);
      console.log("cell content:", JSON.stringify(t.block?.text?.elements?.[0]?.text_run?.content));
    }
  } catch (e: any) {
    console.log("BATCH_FAIL:", String(e?.message ?? e).slice(0, 300));
  }

  await feishuApi(`/drive/v1/files/${obj}?type=docx`, { method: "DELETE", useUserToken: true }, prisma, config);
  console.log("cleaned up");
}

try { await main(); } catch (e: any) { console.log("FAIL:", String(e?.message ?? e).slice(0, 300)); }
finally { await prisma.$disconnect().catch(() => {}); }
