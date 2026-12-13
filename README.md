# 极媒数据 API 调用示例

[极媒数据（Xmedi Data）](https://www.xmedi.cn/)是面向开发者与企业的新媒体数据服务平台，提供微信公众号、视频号、抖音、小红书、快手、微博、B 站、头条、知乎等主流平台的数据 API，以及 TikTok、YouTube、Instagram、X 数据接口、账号动态推送和企业级数据解决方案。

平台支持统一 API 接入、标准 JSON 响应、按次计费，调用成功才扣费。适用于新媒体舆情监测、竞品分析、矩阵账号管理、企业数据看板、BI、知识库和智能体。同时提供企业级数据定制、数据湖和私有化对接。

本仓库提供可直接运行的调用示例与接口描述文件。

- 官网：<https://www.xmedi.cn/>
- 接口文档：<https://www.xmedi.cn/docs>
- 接口目录与在线调试：<https://www.xmedi.cn/docs/apis>
- OpenAPI（在线版，以官网为准）：<https://www.xmedi.cn/api/v1/openapi.json>
- Apifox 文档站：<https://xmedi.apifox.cn/>

## 仓库结构

| 路径 | 内容 |
|------|------|
| `examples/python/` | Python 调用示例（仅标准库，零依赖）：快速开始、游标翻页、错误处理、跨平台搜索 |
| `examples/nodejs/` | Node.js 示例（Node 18+，使用内置 fetch，零依赖）：快速开始、游标翻页、错误处理 |
| `examples/php/` | PHP 示例（cURL 扩展）：快速开始、游标翻页、错误处理。PHP 示例未在本机验证环境，仅保证语法正确 |
| `postman/` | Postman Collection，导入后填入 Key 即可调试全部接口 |
| `openapi/` | OpenAPI 3.0 快照；线上实时版以官网 `openapi.json` 为准 |

## 快速开始

1. 注册账号：<https://www.xmedi.cn/register>
2. 在控制台创建 API Key：<https://www.xmedi.cn/console>
3. 把 Key 写入环境变量：

```bash
# Windows (cmd / PowerShell)
set XMEDI_API_KEY=你的Key

# macOS / Linux
export XMEDI_API_KEY=你的Key
```

4. 任选一语言运行示例：

```bash
python examples/python/xmedi_quickstart.py   # Python 3.8+
node   examples/nodejs/xmedi_quickstart.mjs  # Node.js 18+
php    examples/php/xmedi_quickstart.php     # PHP 8+（cURL）
```

进阶示例（Python）：

```bash
python examples/python/xmedi_cursor_pagination.py      # 游标翻页：拉完一个账号的全部近期笔记
python examples/python/xmedi_error_handling.py         # 错误处理：哪些错误码该重试、哪些不该
python examples/python/xmedi_cross_platform_search.py  # 跨平台搜索：同一关键词搜小红书/抖音/微博

node examples/nodejs/xmedi_cursor_pagination.mjs       # 翻页与错误处理的 Node.js 版同各一份
node examples/nodejs/xmedi_error_handling.mjs
php  examples/php/xmedi_cursor_pagination.php
php  examples/php/xmedi_error_handling.php
```

## 调用约定

| 项 | 值 |
|----|----|
| Base URL | `https://www.xmedi.cn/api/v1` |
| 鉴权 | 请求头 `X-XMEDI-Key: <你的 Key>`，同时兼容 `Authorization: Bearer <Key>` |
| 数据接口 | 一律 `POST`，请求体为 JSON 对象 |
| 计费 | 按次计费，只有 `code = 0`（调用成功）才扣费；参数错误、余额不足、限流、服务异常均不扣费 |
| 余额查询 | `GET /api/v1/account/balance`，免费 |
| 产品目录 | `GET /api/v1/catalog`，免费，返回全部在售接口、单价与限流 |

补充说明：

- `https://api.xmedi.cn/api/v1` 与 `https://www.xmedi.cn/api/v1` 都可以调用，任选其一。
- **翻页用 `cursor`**：列表类接口首页不传 cursor，之后每次回传响应里的 `next_cursor`，直到 `has_more=false`。`page` 参数在多数接口会被忽略（官方参数说明里已注明），不要用它翻页。游标翻页示例见 `examples/python/xmedi_cursor_pagination.py`。
- 部分接口返回里的 `id` 字段已标记废弃（2027-01-31 起不再交付），请读各平台主键字段：抖音 `aweme_id` / `sec_user_id`、小红书 `note_id` / `user_id`、微博 `mid` 等。废弃字段在 OpenAPI 快照里带 `deprecated: true` 标记。

### 响应结构

成功。`meta` 除计费字段外带数据血缘：`observation_id` 是观测编号，同一次观测被复用时不变，用来去重；`observed_at` 是观测时间（UTC），只在 `basis` 为 `reused` 时停在第一次采集的时刻；`basis` 取 `collected`（本次实时获取）、`reused`（复用近期同参数结果）或 `held`（来自已存数据）；`contract_rev` 是字段契约版本；`origin` 固定为 `xmedi.cn`。

```json
{
  "code": 0,
  "message": "ok",
  "data": {},
  "meta": {
    "request_id": "req_xxx",
    "cost_fen": 15,
    "balance_fen": 985,
    "observation_id": "01JCX7Q2M4T8K3N5P6R9S0V1WZ",
    "observed_at": "2026-11-11T08:30:12.345Z",
    "basis": "collected",
    "contract_rev": 1,
    "origin": "xmedi.cn"
  }
}
```

失败（不扣费）。`meta` 只有 `request_id`、`cost_fen`、`balance_fen`，不含血缘字段。服务侧失败的 `error_code` 为 `INTERNAL_ERROR`。余额查询 `GET /account/balance` 没有 `meta` 信封。

```json
{
  "code": 40100,
  "error_code": "UNAUTHORIZED",
  "message": "API Key 无效",
  "data": {},
  "meta": { "request_id": "req_xxx", "cost_fen": 0, "balance_fen": 0 }
}
```

### 错误码

| error_code | HTTP | code | 说明 |
|-----------|------|------|------|
| `VALIDATION_ERROR` | 400 | 40001 | 参数校验失败 |
| `UNAUTHORIZED` | 401 | 40100 | API Key 无效 |
| `INSUFFICIENT_BALANCE` | 402 | 40200 | 余额不足，请充值 |
| `NOT_FOUND` | 404 | 40400 | 接口不存在 |
| `RATE_LIMITED` | 429 | 42900 | 请求过于频繁 |
| `INTERNAL_ERROR` | 500 | 50000 | 接口异常 |
| `NOT_AVAILABLE` | 503 | 50300 | 接口暂不可用 |

## curl 示例

```bash
# 查询余额（免费）
curl "https://www.xmedi.cn/api/v1/account/balance" \
  -H "X-XMEDI-Key: $XMEDI_API_KEY"

# 微博热搜（按次计费，成功才扣费）
# 注：这是官方文档示例形态；实际翻页请用 cursor 回传 next_cursor，page 参数会被忽略
curl -X POST "https://www.xmedi.cn/api/v1/weibo/hot/search" \
  -H "X-XMEDI-Key: $XMEDI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"page":1}'

# 公众号文章详情（传文章 URL）
curl -X POST "https://www.xmedi.cn/api/v1/wechat/articles/detail" \
  -H "X-XMEDI-Key: $XMEDI_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url":"http://mp.weixin.qq.com/s?__biz=MjM5MjAxNDM4MA==&mid=2667026902&idx=1&sn=625cd9b1604b0968a3dcb98380a931ff"}'
```

## 平台与接口覆盖

OpenAPI 快照共 **250 个操作**，按平台分布：`wechat 43 / zhihu 29 / douyin 26 / xhs 25 / instagram 23 / tiktok 22 / weibo 20 / youtube 18 / bilibili 14 / twitter 13 / kuaishou 12 / toutiao 4 / account 1`。

各平台接口目录页：

- [微信公众号](https://www.xmedi.cn/catalog/wechat) · [视频号（同微信目录）](https://www.xmedi.cn/catalog/wechat) · [抖音](https://www.xmedi.cn/catalog/douyin) · [小红书](https://www.xmedi.cn/catalog/xhs)
- [微博](https://www.xmedi.cn/catalog/weibo) · [B 站](https://www.xmedi.cn/catalog/bilibili) · [快手](https://www.xmedi.cn/catalog/kuaishou)
- [TikTok](https://www.xmedi.cn/catalog/tiktok) · [YouTube](https://www.xmedi.cn/catalog/youtube) · [Instagram](https://www.xmedi.cn/catalog/instagram) · [X(Twitter)](https://www.xmedi.cn/catalog/twitter)

值得点名的能力（以契约为准）：小红书蒲公英系列 `/xhs/pgy/*`（博主详情、粉丝画像等 11 个操作）、公众号 `posts/list-pro`（列表直接含阅读数）、知乎热榜 `/zhihu/hot/list`。

## 常见问题

1. **翻页怎么翻？** 列表类接口用游标：首页不传 `cursor`，之后每次原样回传响应里的 `next_cursor`，直到 `has_more=false`。`page` 参数会被忽略，传 `page=2` 返回的还是第一页（契约参数说明里已注明）。演示见 `xmedi_cursor_pagination` 示例。
2. **报错怎么看？** 网关对业务失败也返回 JSON 且 HTTP 状态可能是 4xx/5xx，要判响应体里的 `code` 而不是 HTTP 状态；`code != 0` 时按 `error_code` 分流处理。哪些该重试见 `xmedi_error_handling` 示例。
3. **ID 为什么是字符串？** 抖音 `aweme_id` 最长 19 位、视频号 `feed_id` 20 位，都超出 JavaScript 安全整数范围，任何一环当数字解析都会丢精度。全程按字符串处理。
4. **`id` 和 `aweme_id`/`note_id` 该读哪个？** 列表项里的 `id` 是旧名字段，已标记废弃（2027-01-31 起不再交付）。请读各平台主键：抖音 `aweme_id` / `sec_user_id`、小红书 `note_id` / `user_id`、微博 `mid` 等，旧 `id` 仅作旧数据兜底。
5. **`publish_time` 是什么格式？** 多数平台是 RFC3339 UTC（`Z` 结尾，北京时间 +8），但微博部分接口返回平台原生格式（如 `12月09日 17:32`）。以实测为准，不要假设统一。

## 相关仓库

- [xmedi-mcp](https://github.com/xmedi-data/xmedi-mcp)：MCP 服务端，让 AI 助手直接调用这些接口
- [xmedi-skills](https://github.com/xmedi-data/xmedi-skills)：Agent Skills，配套 MCP 的操作规程
- [xmedi-wechat-monitor](https://github.com/xmedi-data/xmedi-wechat-monitor) / [xmedi-channels-monitor](https://github.com/xmedi-data/xmedi-channels-monitor) / [xmedi-douyin-monitor](https://github.com/xmedi-data/xmedi-douyin-monitor) / [xmedi-xhs-monitor](https://github.com/xmedi-data/xmedi-xhs-monitor)：四个平台的更新监控完整实现

## Postman

1. 导入 `postman/xmedi-data-api.postman_collection.json`
2. 打开集合变量，把 `api_key` 改成你在控制台创建的 Key
3. 各分组下的请求均已按 OpenAPI 填好示例参数，直接发送即可

## License

[MIT](./LICENSE)
