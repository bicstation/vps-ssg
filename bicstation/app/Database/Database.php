<?php

namespace App\Database;

use PDO;
use PDOException;

/**
 * データベース接続を管理するクラス
 */
class Database
{
    /**
     * @var PDO|null 静的プロパティでPDOインスタンスを保持
     */
    private static $pdo = null;

    /**
     * データベースへの接続を返す
     *
     * @return PDO
     * @throws \Exception データベース接続に失敗した場合
     */
    public static function getConnection()
    {
        // 接続がまだ確立されていない場合のみ実行
        if (self::$pdo === null) {
            try {
                // config.phpから設定を読み込む
                $config = require __DIR__ . '/../Config/config.php';
                $dbConfig = $config['database'];

                $dsn = "mysql:host={$dbConfig['host']};dbname={$dbConfig['name']};charset=utf8mb4";
                
                self::$pdo = new PDO($dsn, $dbConfig['user'], $dbConfig['pass'], $dbConfig['options']);
            } catch (PDOException $e) {
                // 接続エラーを適切に処理
                throw new \Exception("Database connection failed: " . $e->getMessage());
            }
        }
        return self::$pdo;
    }
}
