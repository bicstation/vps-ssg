<?php
// public_html/app/Models/Comment.php

namespace App\Models;

use PDO;
use Core\Database;

/**
 * コメント情報を扱うモデル（ポリモーフィックに対応）
 */
class Comment extends Model
{
    protected static $table = 'comments';

    /**
     * 新しいコメントをデータベースに保存する
     *
     * @param array $data コメントデータ
     * @return int 影響を受けた行数
     */
    public static function create(array $data): int
    {
        $sql = "INSERT INTO " . self::$table . " (commentable_id, commentable_type, user_id, comment_text, created_at) VALUES (:commentable_id, :commentable_type, :user_id, :comment_text, :created_at)";
        return self::execute($sql, $data);
    }

    /**
     * 指定されたモデルIDとタイプに関連する全てのコメントを取得する
     *
     * @param int $id コメント対象のID
     * @param string $type コメント対象のタイプ（例: 'articles', 'products'）
     * @return array コメントデータの配列
     */
    public static function findByCommentable(int $id, string $type): array
    {
        $sql = "SELECT c.*, u.username FROM " . self::$table . " c JOIN users u ON c.user_id = u.id WHERE c.commentable_id = :id AND c.commentable_type = :type ORDER BY c.created_at DESC";
        $params = [':id' => $id, ':type' => $type];
        return self::query($sql, $params);
    }

    /**
     * 指定されたユーザーIDに関連する全てのコメントを取得する
     *
     * @param int $userId ユーザーID
     * @return array コメントデータの配列
     */
    public static function findByUserId(int $userId): array
    {
        $sql = "SELECT c.*, u.username, 
                CASE c.commentable_type 
                    WHEN 'articles' THEN a.title 
                    WHEN 'products' THEN p.name 
                    WHEN 'banners' THEN b.name 
                    ELSE '不明' 
                END AS subject_title,
                c.commentable_type
                FROM " . self::$table . " c
                JOIN users u ON c.user_id = u.id
                LEFT JOIN articles a ON c.commentable_type = 'articles' AND c.commentable_id = a.id
                LEFT JOIN products p ON c.commentable_type = 'products' AND c.commentable_id = p.id
                LEFT JOIN banners b ON c.commentable_type = 'banners' AND c.commentable_id = b.id
                WHERE c.user_id = :user_id
                ORDER BY c.created_at DESC";
        $params = [':user_id' => $userId];
        return self::query($sql, $params);
    }

    /**
     * IDでコメントを更新する
     * @param int $id
     * @param array $data 更新データ (例: ['comment_text' => '新しいコメント'])
     * @return int 影響を受けた行数
     */
    public static function update(int $id, array $data): int
    {
        $sql = "UPDATE " . self::$table . " SET comment_text = :comment_text WHERE id = :id";
        $params = [
            ':id' => $id,
            ':comment_text' => $data['comment_text']
        ];
        return self::execute($sql, $params);
    }

    /**
     * IDでコメントを削除する
     * @param int $id
     * @return int 影響を受けた行数
     */
    public static function delete(int $id): int
    {
        $sql = "DELETE FROM " . self::$table . " WHERE id = :id";
        $params = [':id' => $id];
        return self::execute($sql, $params);
    }
}