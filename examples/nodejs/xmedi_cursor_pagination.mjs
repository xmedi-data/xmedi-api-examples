#!/usr/bin/env node
/**
 * 游标翻页示例：用 cursor 拉完一个小红书号的全部近期笔记。
 *
 * 要点（均来自官方契约说明与实测）：
 * - 翻页只认 cursor：首页不传，之后每次回传响应里的 next_cursor，has_more=false 时结束。
 * - page 参数会被忽略：传 page=2 返回的还是第一页，不要用它翻页。
 * - 实测（2026-12-13）大多数账号翻页正常，但个别账号偶发「下一页与上一页完全重复」
 *   （上游会话不稳定）。生产使用建议按 note_id 自行去重，本示例做了演示。
 *
 * 依赖：Node.js 18+（内置 fetch），零第三方依赖。
 * 用法：
 *   export XMEDI_API_KEY=你的Key     # Windows PowerShell: $env:XMEDI_API_KEY="..."
 *   node xmedi_cursor_pagination.mjs [user_id]
 */

const BASE_URL = "https://www.xmedi.cn/api/v1";
const API_KEY = process.env.XMEDI_API_KEY || "";

async function xmediPost(path, body) {
  const resp = await fetch(BASE_URL + path, {
    method: "POST",
    headers: { "X-XMEDI-Key": API_KEY, "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  // 业务失败时网关同样返回 JSON（code != 0），4xx/5xx 也要读 body
  return resp.json();
}

async function* iterUserNotes(userId, maxPages = 5) {
  let cursor = null;
  for (let pageNo = 1; pageNo <= maxPages; pageNo++) {
    const body = { user_id: userId };
    if (cursor) body.cursor = cursor;
    const result = await xmediPost("/xhs/users/notes", body);
    if (result.code !== 0) {
      console.log(`第 ${pageNo} 页失败 error_code=${result.error_code}（本次未扣费，翻页中止）`);
      return;
    }
    const data = result.data || {};
    const items = data.items || [];
    yield [pageNo, items];
    if (!data.has_more || !data.next_cursor) return;
    cursor = data.next_cursor;
  }
}

async function main() {
  if (!API_KEY) {
    console.error("请先设置环境变量 XMEDI_API_KEY（控制台创建：https://www.xmedi.cn/console）");
    process.exit(1);
  }
  const userId = process.argv[2] || "63d11800000000002702bee2"; // 人民日报

  let total = 0;
  let dup = 0;
  const seen = new Set();
  for await (const [pageNo, items] of iterUserNotes(userId)) {
    const fresh = [];
    for (const it of items) {
      // note_id 是 24 位十六进制字符串；id 是旧名字段（2027-01-31 起不再交付），读 note_id
      const nid = it.note_id || it.id;
      if (seen.has(nid)) { dup++; continue; }
      seen.add(nid);
      fresh.push(it);
    }
    total += fresh.length;
    console.log(`第 ${pageNo} 页：${items.length} 条（去重后新增 ${fresh.length} 条）`);
    for (const it of fresh.slice(0, 3)) {
      console.log(`  - [${it.note_id || it.id}] ${it.title || "(无标题)"}`);
    }
    if (fresh.length > 3) console.log(`  … 其余 ${fresh.length - 3} 条略`);
  }
  console.log(`共取得 ${total} 条不重复笔记（过滤重复 ${dup} 条）`);
}

main().catch((e) => { console.error("运行异常：", e.message); process.exit(1); });
