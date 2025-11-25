<?php
// app/Models/Banner.php
 
namespace App\Models;

/**
 * アフィリエイトバナー情報を扱うモデル
 */
class Banner extends Model
{
    protected static $tableName = 'banners';

    /**
     * 全てのアフィリエイトバナーを取得する
     * @return array バナーデータの配列
     */
    public static function getAll(): array
    {
        // categoriesテーブルとJOINしてカテゴリ名も取得する
        $sql = "SELECT b.*, c.name AS category_name FROM " . self::$tableName . " AS b LEFT JOIN categories AS c ON b.category_id = c.id ORDER BY b.id DESC";
        return self::query($sql);
    }

    /**
     * IDを指定して単一のバナーを取得する
     * @param int $id バナーID
     * @return array|null バナーデータ、見つからない場合はnull
     */
    public static function getById(int $id): ?array
    {
        $sql = "SELECT * FROM " . self::$tableName . " WHERE id = :id";
        $params = [':id' => $id];
        $result = self::query($sql, $params);
        return $result[0] ?? null;
    }

    /**
     * 新しいバナーをデータベースに登録する (Create)
     * @param array $data 登録するバナーデータ
     * @return int 影響を受けた行数
     */
    public static function create(array $data): int
    {
        $sql = "INSERT INTO " . self::$tableName . " (name, image_url, link_url, description, category_id, reward, epc, created_at, updated_at) VALUES (:name, :image_url, :link_url, :description, :category_id, :reward, :epc, NOW(), NOW())";
        $params = [
            ':name' => $data['name'] ?? null,
            ':image_url' => $data['image_url'] ?? null,
            ':link_url' => $data['link_url'] ?? null,
            ':description' => $data['description'] ?? null,
            ':category_id' => $data['category_id'] ?? null,
            ':reward' => $data['reward'] ?? null,
            ':epc' => $data['epc'] ?? null
        ];
        return self::execute($sql, $params);
    }

    /**
     * バナー情報を更新する (Update)
     * @param int $id 更新するバナーのID
     * @param array $data 更新するデータ
     * @return int 影響を受けた行数
     */
    public static function update(int $id, array $data): int
    {
        $sql = "UPDATE " . self::$tableName . " SET name = :name, image_url = :image_url, link_url = :link_url, description = :description, category_id = :category_id, reward = :reward, epc = :epc, updated_at = NOW() WHERE id = :id";
        $params = [
            ':id' => $id,
            ':name' => $data['name'] ?? null,
            ':image_url' => $data['image_url'] ?? null,
            ':link_url' => $data['link_url'] ?? null,
            ':description' => $data['description'] ?? null,
            ':category_id' => $data['category_id'] ?? null,
            ':reward' => $data['reward'] ?? null,
            ':epc' => $data['epc'] ?? null
        ];
        return self::execute($sql, $params);
    }

    /**
     * バナーを削除する (Delete)
     * @param int $id 削除するバナーのID
     * @return int 影響を受けた行数
     */
    public static function delete(int $id): int
    {
        $sql = "DELETE FROM " . self::$tableName . " WHERE id = :id";
        $params = [':id' => $id];
        return self::execute($sql, $params);
    }
}
