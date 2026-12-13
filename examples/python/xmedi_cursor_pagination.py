#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""游标翻页示例：用 cursor 拉完一个小红书号的全部近期笔记。

要点（均来自官方契约说明与实测）：
- 翻页只认 cursor：首页不传，之后每次回传响应里的 next_cursor，has_more=false 时结束。
- page 参数会被忽略：传 page=2 返回的还是第一页，不要用它翻页。
- 不同接口的翻页行为可能略有差异（比如微博 search/posts 的 page 说明与其他接口不同），
  统一用 cursor 是最稳妥的方式；如果响应里没有 next_cursor，说明该接口不支持翻页。
- 实测（2026-12-13）大多数账号翻页正常，但个别账号偶发「下一页与上一页完全重复」
  （上游会话不稳定）。生产使用建议按 note_id 自行去重，本示例做了演示。

用法：
    export XMEDI_API_KEY=你的Key
    python xmedi_cursor_pagination.py [user_id]
"""
import json
import os
import sys
import urllib.error
import urllib.request

BASE_URL = "https://www.xmedi.cn/api/v1"
API_KEY = os.environ.get("XMEDI_API_KEY", "")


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


def iter_user_notes(user_id: str, max_pages: int = 5):
    """逐页产出小红书用户笔记。演示游标翻页的标准写法。"""
    cursor = None
    for page_no in range(1, max_pages + 1):
        body = {"user_id": user_id}
        if cursor:
            body["cursor"] = cursor
        result = xmedi_post("/xhs/users/notes", body)
        if result.get("code") != 0:
            print(f"第 {page_no} 页失败 error_code={result.get('error_code')}（本次未扣费，翻页中止）")
            return
        data = result.get("data") or {}
        items = data.get("items") or []
        yield page_no, items
        # has_more=false 或没有 next_cursor 就是最后一页
        if not data.get("has_more") or not data.get("next_cursor"):
            return
        cursor = data["next_cursor"]


def main() -> None:
    if not API_KEY:
        sys.exit("请先设置环境变量 XMEDI_API_KEY（控制台创建：https://www.xmedi.cn/console）")
    user_id = sys.argv[1] if len(sys.argv) > 1 else "63d11800000000002702bee2"  # 人民日报

    total = 0
    seen = set()
    dup = 0
    for page_no, items in iter_user_notes(user_id):
        fresh = []
        for it in items:
            nid = it.get("note_id") or it.get("id")
            if nid in seen:
                dup += 1
                continue
            seen.add(nid)
            fresh.append(it)
        total += len(fresh)
        print(f"第 {page_no} 页：{len(items)} 条（去重后新增 {len(fresh)} 条）")
        for it in fresh[:3]:
            # note_id 是 24 位十六进制字符串；id 是旧名字段（2027-01-31 起不再交付），读 note_id
            print(f"  - [{it.get('note_id') or it.get('id')}] {it.get('title') or '(无标题)'}")
        if len(fresh) > 3:
            print(f"  … 其余 {len(fresh) - 3} 条略")
    print(f"共取得 {total} 条不重复笔记（过滤重复 {dup} 条）")


if __name__ == "__main__":
    main()
