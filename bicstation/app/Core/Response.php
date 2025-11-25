<?php
// public_html/app/Core/Response.php

namespace Core;

/**
 * HTTPレスポンスを扱うクラス
 * 主にリダイレクトやHTTPステータスコードの送信を管理します。
 */
class Response
{
    /**
     * 指定されたURLにリダイレクトします。
     *
     * @param string $url リダイレクト先のURL
     */
    public static function redirect(string $url)
    {
        // ヘッダーを送信してリダイレクト
        header("Location: " . $url);
        exit;
    }

    /**
     * HTTP 404 Not Found レスポンスを送信します。
     *
     * @param string|null $message エラーメッセージ
     */
    public static function notFound(?string $message = 'Page not found')
    {
        header("HTTP/1.0 404 Not Found");
        echo $message;
        exit;
    }
    
    /**
     * JSONレスポンスを送信します。
     *
     * @param mixed $data 送信するデータ
     * @param int $statusCode HTTPステータスコード (デフォルト: 200)
     */
    public static function json($data, int $statusCode = 200)
    {
        // HTTPステータスコードを設定
        http_response_code($statusCode);
        // Content-Typeヘッダーを設定
        header('Content-Type: application/json');
        // データをJSON形式に変換して出力
        echo json_encode($data);
        exit;
    }
}
