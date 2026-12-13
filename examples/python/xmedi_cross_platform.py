#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跨平台热搜聚合示例：一次拉取微博、抖音、B 站的热榜，打印各平台前 5 条。

演示点：
- 三个平台的接口路径不同、返回结构一致（data.items[]），一套代码就能遍历。
- 各平台的字段名不一样：微博/抖音/B 站榜单的标题字段都是 keyword，但微博 hot_value 可能整榜为 0
  （以 rank 为准），B 站没有热度值只有排名。聚合展示时按各自字段处理，不要假设结构完全相同。
- 单平台失败不影响其他平台（失败不扣费，打印错误继续）。

用法：
    export XMEDI_API_KEY=你的Key
    python xmedi_cross_platform.py
"""
import json
import os
import sys
import urllib.error
import urllib.request

BASE_URL = "https://www.xmedi.cn/api/v1"
API_KEY = os.environ.get("XMEDI_API_KEY", "")

# 平台榜单配置：路径、标题字段、热度字段（None 表示无热度值）
BOARDS = [
    ("微博热搜", "/weibo/hot/board", "keyword", "hot_value"),
    ("抖音热搜", "/douyin/hot/search", "keyword", "hot_value"),
    ("B站热搜", "/bilibili/hot/search", "keyword", None),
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


def main() -> None:
    if not API_KEY:
        sys.exit("请先设置环境变量 XMEDI_API_KEY（控制台创建：https://www.xmedi.cn/console）")

    for name, path, title_key, hot_key in BOARDS:
        result = xmedi_post(path, {})
        if result.get("code") != 0:
            print(f"\n【{name}】失败 error_code={result.get('error_code')}（本次未扣费，跳过该平台）")
            continue
        items = (result.get("data") or {}).get("items") or []
        print(f"\n【{name}】共 {len(items)} 条，前 5：")
        for it in items[:5]:
            title = it.get(title_key) or it.get("title") or "(无标题)"
            hot = f"（热度 {it[hot_key]}）" if hot_key and it.get(hot_key) not in (None, "") else ""
            rank = it.get("rank")
            rank_text = f"{rank}. " if rank is not None else "- "
            print(f"  {rank_text}{title}{hot}")


if __name__ == "__main__":
    main()
