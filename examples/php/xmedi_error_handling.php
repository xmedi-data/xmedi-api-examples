<?php
/**
 * 错误处理示例：演示各 error_code 的推荐处理方式。
 *
 * - UNAUTHORIZED / VALIDATION_ERROR / INSUFFICIENT_BALANCE：不要重试，重试也是同样的结果。
 * - RATE_LIMITED / INTERNAL_ERROR / UPSTREAM_ERROR / 网络错误：可以隔几秒重试，建议最多 2～3 次。
 * - 所有失败都不扣费（code != 0 时 cost_fen 为 0），重试没有额外成本，但要控制频率。
 * - meta.request_id 建议记进日志：排查问题时凭它可以定位到具体一次调用。
 *
 * 依赖：PHP 8+（cURL 扩展）。
 * 用法：
 *   export XMEDI_API_KEY=你的Key
 *   php xmedi_error_handling.php
 */

const BASE_URL = "https://www.xmedi.cn/api/v1";
$API_KEY = getenv("XMEDI_API_KEY") ?: "";

// 重试没有意义：结果不会变
const FATAL_CODES = ["VALIDATION_ERROR", "UNAUTHORIZED", "INSUFFICIENT_BALANCE", "NOT_FOUND"];
// 可以隔几秒重试
const RETRYABLE_CODES = ["RATE_LIMITED", "INTERNAL_ERROR", "UPSTREAM_ERROR", "NOT_AVAILABLE", "NETWORK_ERROR"];

function xmedi_post_once(string $path, array $body, string $apiKey): array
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
    $errno = curl_errno($ch);
    curl_close($ch);
    if ($errno) {
        // 网络层错误没有 JSON 响应体，包成同样的结构统一处理
        return ["code" => -1, "error_code" => "NETWORK_ERROR", "message" => "curl error {$errno}", "data" => [], "meta" => []];
    }
    return json_decode($raw ?: "{}", true) ?: [];
}

function xmedi_post(string $path, array $body, string $apiKey, int $maxRetries = 2): array
{
    for ($attempt = 0; $attempt <= $maxRetries; $attempt++) {
        $result = xmedi_post_once($path, $body, $apiKey);
        $code = $result["error_code"] ?? "";
        if (($result["code"] ?? -1) === 0) {
            return $result;
        }
        if (in_array($code, FATAL_CODES, true) || $attempt >= $maxRetries) {
            return $result;
        }
        if (in_array($code, RETRYABLE_CODES, true)) {
            echo "  {$code}，2 秒后重试（第 " . ($attempt + 1) . " 次）…\n";
            sleep(2);
            continue;
        }
        return $result; // 未识别的错误码：不重试，交给调用方判断
    }
    return $result;
}

function main(): void
{
    global $API_KEY;
    if (!$API_KEY) {
        fwrite(STDERR, "请先设置环境变量 XMEDI_API_KEY（控制台创建：https://www.xmedi.cn/console）\n");
        exit(1);
    }

    // 1) 故意传错参数，演示 VALIDATION_ERROR（不会被重试）
    echo "【参数错误示例】调用 /xhs/users/notes 但不传 user_id / share_url：\n";
    $bad = xmedi_post("/xhs/users/notes", [], $API_KEY);
    echo "  code=" . ($bad["code"] ?? "?") . " error_code=" . ($bad["error_code"] ?? "?")
        . " message=" . ($bad["message"] ?? "") . "\n";
    echo "  cost_fen=" . ($bad["meta"]["cost_fen"] ?? "?") . "（失败不扣费）\n";

    // 2) 正常调用，演示成功路径与 request_id 记录
    echo "\n【正常调用】微博热搜榜：\n";
    $ok = xmedi_post("/weibo/hot/board", [], $API_KEY);
    if (($ok["code"] ?? -1) === 0) {
        $items = $ok["data"]["items"] ?? [];
        echo "  成功，" . count($items) . " 条。request_id=" . ($ok["meta"]["request_id"] ?? "?") . "（建议记入日志）\n";
    } else {
        echo "  最终失败 error_code=" . ($ok["error_code"] ?? "?")
            . " request_id=" . ($ok["meta"]["request_id"] ?? "?") . "\n";
    }
}

main();
