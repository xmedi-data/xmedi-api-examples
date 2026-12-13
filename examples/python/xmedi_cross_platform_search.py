#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跨平台搜索示例：同一个关键词搜小红书、抖音、微博，输出统一格式的结果表。

演示点：
- 三个平台的搜索接口入参一致（keyword 必填），返回结构一致（data.items[]），一套代码就能遍历。
- 字段差异要按平台处理：作者都是 author.name，但时间格式不同——小红书/抖音是 RFC3339 UTC，
  微博是平台原生格式（如「12月09日 17:32」），不要假设统一。
- 单平台失败不影响其他平台（失败不扣费，打印错误继续）。

依赖：Python 3.8+，仅标准库，零第三方依赖。
用法：
    export XMEDI_API_KEY=你的Key     # Windows PowerShell: $env:XMEDI_API_KEY="..."
    python xmedi_cross_platform_search.py [关键词]     # 默认关键词「航展」
"""
import json
import os
import sys
import urllib.error
import urllib.request

BASE_URL = "https://www.xmedi.cn/api/v1"
API_KEY = os.environ.get("XMEDI_API_KEY", "")

# 平台配置：展示名、接口路径。三个接口的入参都是 {"keyword": ...}
PLATFORMS = [
    ("小红书", "/xhs/notes/search"),
    ("抖音", "/douyin/search/videos"),
    ("微博", "/weibo/search/posts"),
]


def xmedi_post(path: str, body: dict) -> dict:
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


def author_name(item: dict) -> str:
    author = item.get("author")
    if isinstance(author, dict):
        return author.get("name") or ""
    return str(author or "")


def main() -> None:
    if not API_KEY:
        sys.exit("请先设置环境变量 XMEDI_API_KEY（控制台创建：https://www.xmedi.cn/console）")
    keyword = sys.argv[1] if len(sys.argv) > 1 else "航展"

    print(f"关键词「{keyword}」跨平台搜索结果：\n")
    print(f"{'平台':<6} {'标题':<40} {'作者':<16} 链接")

    for name, path in PLATFORMS:
        result = xmedi_post(path, {"keyword": keyword})
        if result.get("code") != 0:
            print(f"{name:<6} 查询失败 error_code={result.get('error_code')}（本次未扣费，跳过该平台）")
            continue
        items = (result.get("data") or {}).get("items") or []
        if not items:
            print(f"{name:<6} 无结果")
            continue
        for it in items[:5]:
            title = (it.get("title") or "(无标题)").replace("\n", " ")[:38]
            print(f"{name:<6} {title:<40} {author_name(it)[:14]:<16} {it.get('url') or ''}")
        if len(items) > 5:
            print(f"{name:<6} ……共 {len(items)} 条，以上前 5")


if __name__ == "__main__":
    main()
