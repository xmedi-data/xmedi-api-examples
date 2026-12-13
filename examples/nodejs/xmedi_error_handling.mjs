#!/usr/bin/env node
/**
 * 错误处理示例：演示各 error_code 的推荐处理方式。
 *
 * - UNAUTHORIZED / VALIDATION_ERROR / INSUFFICIENT_BALANCE：不要重试，重试也是同样的结果。
 * - RATE_LIMITED / INTERNAL_ERROR / UPSTREAM_ERROR / 网络错误：可以隔几秒重试，建议最多 2～3 次。
 * - 所有失败都不扣费（code != 0 时 cost_fen 为 0），重试没有额外成本，但要控制频率。
 * - meta.request_id 建议记进日志：排查问题时凭它可以定位到具体一次调用。
 *
 * 依赖：Node.js 18+（内置 fetch），零第三方依赖。
 * 用法：
 *   export XMEDI_API_KEY=你的Key
 *   node xmedi_error_handling.mjs
 */

const BASE_URL = "https://www.xmedi.cn/api/v1";
const API_KEY = process.env.XMEDI_API_KEY || "";

// 重试没有意义：结果不会变
const FATAL_CODES = new Set(["VALIDATION_ERROR", "UNAUTHORIZED", "INSUFFICIENT_BALANCE", "NOT_FOUND"]);
// 可以隔几秒重试
const RETRYABLE_CODES = new Set(["RATE_LIMITED", "INTERNAL_ERROR", "UPSTREAM_ERROR", "NOT_AVAILABLE", "NETWORK_ERROR"]);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function xmediPostOnce(path, body) {
  try {
    const resp = await fetch(BASE_URL + path, {
      method: "POST",
      headers: { "X-XMEDI-Key": API_KEY, "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    return await resp.json();
  } catch (e) {
    // 网络层错误没有 JSON 响应体，包成同样的结构统一处理
    return { code: -1, error_code: "NETWORK_ERROR", message: String(e.message || e), data: {}, meta: {} };
  }
}

async function xmediPost(path, body, maxRetries = 2) {
  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    const result = await xmediPostOnce(path, body);
    const code = result.error_code;
    if (result.code === 0) return result;
    if (FATAL_CODES.has(code) || attempt >= maxRetries) return result;
    if (RETRYABLE_CODES.has(code)) {
      console.log(`  ${code}，2 秒后重试（第 ${attempt + 1} 次）…`);
      await sleep(2000);
      continue;
    }
    return result; // 未识别的错误码：不重试，交给调用方判断
  }
}

async function main() {
  if (!API_KEY) {
    console.error("请先设置环境变量 XMEDI_API_KEY（控制台创建：https://www.xmedi.cn/console）");
    process.exit(1);
  }

  // 1) 故意传错参数，演示 VALIDATION_ERROR（不会被重试）
  console.log("【参数错误示例】调用 /xhs/users/notes 但不传 user_id / share_url：");
  const bad = await xmediPost("/xhs/users/notes", {});
  console.log(`  code=${bad.code} error_code=${bad.error_code} message=${bad.message}`);
  console.log(`  cost_fen=${(bad.meta || {}).cost_fen}（失败不扣费）`);

  // 2) 正常调用，演示成功路径与 request_id 记录
  console.log("\n【正常调用】微博热搜榜：");
  const ok = await xmediPost("/weibo/hot/board", {});
  if (ok.code === 0) {
    const meta = ok.meta || {};
    const items = (ok.data || {}).items || [];
    console.log(`  成功，${items.length} 条。request_id=${meta.request_id}（建议记入日志）`);
  } else {
    console.log(`  最终失败 error_code=${ok.error_code} request_id=${(ok.meta || {}).request_id}`);
  }
}

main().catch((e) => { console.error("运行异常：", e.message); process.exit(1); });
