<?php
/**
 * 游标翻页示例：用 cursor 拉完一个小红书号的全部近期笔记。
 *
 * 要点（均来自官方契约说明与实测）：
 * - 翻页只认 cursor：首页不传，之后每次回传响应里的 next_cursor，has_more=false 时结束。
 * - page 参数会被忽略：传 page=2 返回的还是第一页，不要用它翻页。
 * - 实测（2026-12-13）大多数账号翻页正常，但个别账号偶发「下一页与上一页完全重复」
 *   （上游会话不稳定）。生产使用建议按 note_id 自行去重，本示例做了演示。
 *
 * 依赖：PHP 8+（cURL 扩展）。
 * 用法：
 *   export XMEDI_API_KEY=你的Key     # Windows PowerShell: $env:XMEDI_API_KEY="..."
 *   php xmedi_cursor_pagination.php [user_id]
 */

const BASE_URL = "https://www.xmedi.cn/api/v1";
$API_KEY = getenv("XMEDI_API_KEY") ?: "";

function xmedi_post(string $path, array $body, string $apiKey): array
{
    $ch = curl_init(BASE_URL . $path);
    curl_setopt_array($ch, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_POST => true,
        CURLOPT_TIMEOUT => 30,
        CURLOPT_HTTPHEADER => [
            "X-XMEDI-Key: " . $apiKey,
            "Content-Type: application/json",
        ],
        CURLOPT_POSTFIELDS => json_encode($body, JSON_UNESCAPED_UNICODE),
    ]);
    $raw = curl_exec($ch);
    curl_close($ch);
    // 业务失败时网关同样返回 JSON（code != 0），4xx/5xx 也要读 body
    return json_decode($raw ?: "{}", true) ?: [];
}

function main(): void
{
    global $API_KEY, $argv;
    if (!$API_KEY) {
        fwrite(STDERR, "请先设置环境变量 XMEDI_API_KEY（控制台创建：https://www.xmedi.cn/console）\n");
        exit(1);
    }
    $userId = $argv[1] ?? "63d11800000000002702bee2"; // 人民日报

    $total = 0;
    $dup = 0;
    $seen = [];
    $cursor = null;

    for ($pageNo = 1; $pageNo <= 5; $pageNo++) {
        $body = ["user_id" => $userId];
        if ($cursor) {
            $body["cursor"] = $cursor;
        }
        $result = xmedi_post("/xhs/users/notes", $body, $API_KEY);
        if (($result["code"] ?? -1) !== 0) {
            echo "第 {$pageNo} 页失败 error_code=" . ($result["error_code"] ?? "UNKNOWN") . "（本次未扣费，翻页中止）\n";
            break;
        }
        $data = $result["data"] ?? [];
        $items = $data["items"] ?? [];
        $fresh = [];
        foreach ($items as $it) {
            // note_id 是 24 位十六进制字符串；id 是旧名字段（2027-01-31 起不再交付），读 note_id
            $nid = $it["note_id"] ?? ($it["id"] ?? "");
            if (isset($seen[$nid])) {
                $dup++;
                continue;
            }
            $seen[$nid] = true;
            $fresh[] = $it;
        }
        $total += count($fresh);
        echo "第 {$pageNo} 页：" . count($items) . " 条（去重后新增 " . count($fresh) . " 条）\n";
        foreach (array_slice($fresh, 0, 3) as $it) {
            echo "  - [" . ($it["note_id"] ?? ($it["id"] ?? "")) . "] " . ($it["title"] ?? "(无标题)") . "\n";
        }
        if (count($fresh) > 3) {
            echo "  … 其余 " . (count($fresh) - 3) . " 条略\n";
        }
        if (empty($data["has_more"]) || empty($data["next_cursor"])) {
            break;
        }
        $cursor = $data["next_cursor"];
    }
    echo "共取得 {$total} 条不重复笔记（过滤重复 {$dup} 条）\n";
}

main();
