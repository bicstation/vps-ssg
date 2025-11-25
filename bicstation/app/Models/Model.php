<?php
// public_html/app/Models/Model.php 

namespace App\Models;

use PDO;
use PDOException;
use App\Database\Database;

/**
 * すべてのモデルの基底クラス
 * データベース接続と基本的なクエリ操作を提供
 */
class Model
{
    /**
     * @var PDO|null PDOインスタンスを保持
     */
    protected static $pdo = null;

    /**
     * @var string モデルが関連付けられているテーブル名
     */
    protected static $tableName;

    /**
     * コンストラクタでデータベース接続を取得
     */
    public function __construct()
    {
        // データベース接続をDatabaseクラスに任せる
        try {
            self::$pdo = Database::getConnection();
        } catch (\Exception $e) {
            // 接続エラーを適切に処理
            error_log("Database Connection Error: " . $e->getMessage());
            die("データベース接続エラーが発生しました。");
        }
    }

    /**
     * 関連テーブルのすべてのレコードを取得する
     * @return array クエリ結果の配列
     */
    public static function getAll(): array
    {
        $sql = "SELECT * FROM " . static::$tableName . " ORDER BY id DESC";
        return static::query($sql);
    }

    /**
     * SELECTクエリを実行し、結果を取得する
     * @param string $sql 実行するSQL文
     * @param array $params プリペアドステートメントのパラメータ
     * @return array クエリ結果の配列
     */
    protected static function query(string $sql, array $params = []): array
    {
        // 接続を確認（コンストラクタで確立済み）
        if (self::$pdo === null) {
            new static(); // 再接続を試みる
        }

        try {
            $stmt = self::$pdo->prepare($sql);
            $stmt->execute($params);
            return $stmt->fetchAll();
        } catch (PDOException $e) {
            // エラーログに詳細を記録
            error_log("SQL Query Error: " . $e->getMessage() . " in SQL: " . $sql);
            
            // 本番環境では詳細なエラーメッセージをユーザーに表示しない
            $config = require __DIR__ . '/../../config.php';
            if ($config['app']['debug_mode']) {
                die("データベースクエリエラーが発生しました: " . $e->getMessage());
            } else {
                die("データベースクエリエラーが発生しました。");
            }
        }
    }

    /**
     * INSERT, UPDATE, DELETE クエリを実行する
     * @param string $sql 実行するSQL文
     * @param array $params プリペアドステートメントのパラメータ
     * @return int 影響を受けた行数
     */
    protected static function execute(string $sql, array $params = []): int
    {
        // 接続を確認（コンストラクタで確立済み）
        if (self::$pdo === null) {
            new static(); // 再接続を試みる
        }

        try {
            $stmt = self::$pdo->prepare($sql);
            $stmt->execute($params);
            return $stmt->rowCount();
        } catch (PDOException $e) {
            // エラーログに詳細を記録
            error_log("SQL Execution Error: " . $e->getMessage() . " in SQL: " . $sql);
            
            // 本番環境では詳細なエラーメッセージをユーザーに表示しない
            $config = require __DIR__ . '/../../app/Config/config.php';
            if ($config['app']['debug_mode']) {
                die("データベース操作エラーが発生しました: " . $e->getMessage());
            } else {
                die("データベース操作エラーが発生しました。");
            }
        }
    }
    
    /**
     * すべてのレコードをオブジェクトの配列として取得する静的メソッド
     * @return array
     */
    public static function all(): array
    {
        // コンストラクタを呼び出してデータベース接続を確立
        if (self::$pdo === null) {
            new static();
        }
        
        try {
            // クラス名からテーブル名を推測
            $className = static::class;
            $tableName = self::getTableNameFromClassName($className);

            $stmt = self::$pdo->prepare("SELECT * FROM " . $tableName);
            $stmt->execute();

            // レコードをオブジェクトの配列として返す
            return $stmt->fetchAll(PDO::FETCH_CLASS, $className);
        } catch (PDOException $e) {
            // エラーハンドリング
            error_log("Error: " . $e->getMessage());
            return [];
        }
    }
    
    /**
     * クラス名からテーブル名を生成するヘルパー関数
     * @param string $className
     * @return string
     */
    private static function getTableNameFromClassName($className): string
    {
        $parts = explode('\\', $className);
        $name = end($parts);
        return strtolower($name) . 's'; // 複数形にする
    }
}