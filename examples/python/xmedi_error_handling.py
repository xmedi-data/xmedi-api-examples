#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""错误处理示例：演示各 error_code 的推荐处理方式。

- UNAUTHORIZED / VALIDATION_ERROR / INSUFFICIENT_BALANCE：不要重试，重试也是同样的结果。
- RATE_LIMITED / INTERNAL_ERROR / UPSTREAM_ERROR / 网络错误：可以隔几秒重试，建议最多 2～3 次。
- 所有失败都不扣费（code != 0 时 cost_fen 为 0），重试没有额外成本，但要控制频率。
- meta.request_id 建议记进日志：排查问题时凭它可以定位到具体一次调用。

用法：
    export XMEDI_API_KEY=你的Key
    python xmedi_error_handling.py
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE_URL = "https://www.xmedi.cn/api/v1"
API_KEY = os.environ.get("XMEDI_API_KEY", "")

# 重试没有意义：结果不会变
FATAL_CODES = {"VALIDATION_ERROR", "UNAUTHORIZED", "INSUFFICIENT_BALANCE", "NOT_FOUND"}
# 可以隔几秒重试
RETRYABLE_CODES = {"RATE_LIMITED", "INTERNAL_ERROR", "UPSTREAM_ERROR", "NOT_AVAILABLE", "NETWORK_ERROR"}


def xmedi_post_once(path: str, body: dict) -> dict:
    req = urllib.request.Request(
        BASE_URL + path,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"X-XMEDI-Key": API_KEY, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode("utf-8"))
    except urllib.error.URLError as e:
        # 网络层错误没有 JSON 响应体，包成同样的结构统一处理
        return {"code": -1, "error_code": "NETWORK_ERROR", "message": str(e.reason), "data": {}, "meta": {}}


def xmedi_post(path: str, body: dict, max_retries: int = 2) -> dict:
    """带重试的调用。只对可重试的错误重试，间隔 2 秒。"""
    for attempt in range(max_retries + 1):
        result = xmedi_post_once(path, body)
        code = result.get("error_code")
        if result.get("code") == 0:
            return result
        if code in FATAL_CODES or attempt >= max_retries:
            return result
        if code in RETRYABLE_CODES:
            print(f"  {code}，2 秒后重试（第 {attempt + 1} 次）…")
            time.sleep(2)
            continue
        return result  # 未识别的错误码：不重试，交给调用方判断
    return result


def main() -> None:
    if not API_KEY:
        sys.exit("请先设置环境变量 XMEDI_API_KEY（控制台创建：https://www.xmedi.cn/console）")

    # 1) 故意传错参数，演示 VALIDATION_ERROR（不会被重试）
    print("【参数错误示例】调用 /xhs/users/notes 但不传 user_id / share_url：")
    bad = xmedi_post("/xhs/users/notes", {})
    print(f"  code={bad.get('code')} error_code={bad.get('error_code')} message={bad.get('message')}")
    print(f"  cost_fen={bad.get('meta', {}).get('cost_fen')}（失败不扣费）")

    # 2) 正常调用，演示成功路径与 request_id 记录
    print("\n【正常调用】微博热搜榜：")
    ok = xmedi_post("/weibo/hot/board", {})
    if ok.get("code") == 0:
        meta = ok.get("meta", {})
        items = (ok.get("data") or {}).get("items") or []
        print(f"  成功，{len(items)} 条。request_id={meta.get('request_id')}（建议记入日志）")
    else:
        print(f"  最终失败 error_code={ok.get('error_code')} request_id={ok.get('meta', {}).get('request_id')}")


if __name__ == "__main__":
    main()
