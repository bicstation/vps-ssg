<?php
//public_html/app/Models/Articles.php

namespace App\Models;

// 同じディレクトリにあるModel.phpは、
// composer.jsonとオートローダーの設定により自動的に読み込まれます。
// そのため、require_once文は不要です。
use App\Models\Model;

/**
 * 記事情報を扱うモデル
 */
class Articles extends Model
{
    protected static $tableName = 'articles';

    /**
     * 全ての記事を取得する
     * @return array 記事データの配列
     */
    public static function getAll(): array
    {
        $sql = "SELECT * FROM " . self::$tableName . " ORDER BY id DESC";
        return self::query($sql);
    }

    /**
     * IDを指定して単一の記事を取得する
     * @param int $id 記事ID
     * @return array|null 記事データ、見つからない場合はnull
     */
    public static function getById(int $id): ?array
    {
        $sql = "SELECT * FROM " . self::$tableName . " WHERE id = :id";
        $params = [':id' => $id];
        $result = self::query($sql, $params);
        return $result[0] ?? null;
    }

    /**
     * 新しい記事をデータベースに登録する (Create)
     * @param array $data 登録する記事データ
     * @return int 影響を受けた行数
     */
    public static function create(array $data): int
    {
        $sql = "INSERT INTO " . self::$tableName . " (title, body, user_id, category, created_at, updated_at) VALUES (:title, :body, :user_id, :category, NOW(), NOW())";
        $params = [
            ':title' => $data['title'] ?? null,
            ':body' => $data['body'] ?? null,
            ':user_id' => $data['user_id'] ?? null,
            ':category' => $data['category'] ?? null
        ];
        return self::execute($sql, $params);
    }

    /**
     * 記事を更新する (Update)
     * @param int $id 更新する記事のID
     * @param array $data 更新するデータ
     * @return int 影響を受けた行数
     */
    public static function update(int $id, array $data): int
    {
        $sql = "UPDATE " . self::$tableName . " SET title = :title, body = :body, category = :category, updated_at = NOW() WHERE id = :id";
        $params = [
            ':id' => $id,
            ':title' => $data['title'] ?? null,
            ':body' => $data['body'] ?? null,
            ':category' => $data['category'] ?? null
        ];
        return self::execute($sql, $params);
    }

    /**
     * 記事を削除する (Delete)
     * @param int $id 削除する記事のID
     * @return int 影響を受けた行数
     */
    public static function delete(int $id): int
    {
        $sql = "DELETE FROM " . self::$tableName . " WHERE id = :id";
        $params = [':id' => $id];
        return self::execute($sql, $params);
    }
}
