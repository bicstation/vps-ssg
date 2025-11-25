<?php
// app/Models/Category.php

namespace App\Models;

// データベース接続クラスをuse文でインポート
use App\Database\Database;
use PDO;

class Category
{
    /**
     * @var string データベースのテーブル名
     */
    protected $table = 'categories';

    /**
     * @var PDO|null PDOインスタンス
     */
    protected $pdo;

    public function __construct()
    {
        // App\Database\Database::getConnection()を使用してPDOインスタンスを取得
        try {
            $this->pdo = Database::getConnection();
        } catch (\Exception $e) {
            // 接続エラーの適切な処理
            error_log("Database connection failed in Category model: " . $e->getMessage());
            die("データベース接続エラーが発生しました。");
        }
    }

    /**
     * 全てのカテゴリを取得する
     * @return array カテゴリデータの配列
     */
    public function all(): array
    {
        $stmt = $this->pdo->query("SELECT * FROM {$this->table}");
        return $stmt->fetchAll(PDO::FETCH_ASSOC);
    }
    
    /**
     * カテゴリをIDで取得
     * @param int $id カテゴリID
     * @return array|false カテゴリデータの連想配列、または見つからない場合はfalse
     */
    public function find(int $id)
    {
        $stmt = $this->pdo->prepare("SELECT * FROM {$this->table} WHERE id = ?");
        $stmt->execute([$id]);
        return $stmt->fetch(PDO::FETCH_ASSOC);
    }

    /**
     * 新しいカテゴリを作成する
     * @param array $data 作成するカテゴリのデータ
     * @return bool 成功した場合はtrue、失敗した場合はfalse
     */
    public function create(array $data): bool
    {
        $sql = "INSERT INTO {$this->table} (name, parent_id) VALUES (?, ?)";
        $stmt = $this->pdo->prepare($sql);
        $parentId = $data['parent_id'] ?? null;
        return $stmt->execute([$data['name'], $parentId]);
    }

    /**
     * カテゴリを更新する
     * @param int $id 更新するカテゴリのID
     * @param array $data 更新するカテゴリのデータ
     * @return bool 成功した場合はtrue、失敗した場合はfalse
     */
    public function update(int $id, array $data): bool
    {
        $sql = "UPDATE {$this->table} SET name = ?, parent_id = ? WHERE id = ?";
        $stmt = $this->pdo->prepare($sql);
        $parentId = $data['parent_id'] ?? null;
        return $stmt->execute([$data['name'], $parentId, $id]);
    }

    /**
     * カテゴリを削除する
     * @param int $id 削除するカテゴリのID
     * @return bool 成功した場合はtrue、失敗した場合はfalse
     */
    public function delete(int $id): bool
    {
        $sql = "DELETE FROM {$this->table} WHERE id = ?";
        $stmt = $this->pdo->prepare($sql);
        return $stmt->execute([$id]);
    }
}
