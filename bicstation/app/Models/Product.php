<?php
// public_html/app/Models/Product.php

namespace App\Models;

use PDO;
use PDOException;

/**
 * パソコン商品情報を扱うモデル
 * 基底モデルを継承
 */
class Product extends Model
{
    /**
     * 全てのパソコン商品を取得する (Read)
     * @return array 商品データの配列
     */
    public static function getAllProducts(): array
    {
        $sql = "SELECT * FROM products ORDER BY created_at DESC";
        return self::query($sql);
    }

    /**
     * IDを指定して単一のパソコン商品を取得する (Read)
     * @param int $id 商品ID
     * @return array|null 商品データ、見つからない場合はnull
     */
    public static function getProductById(int $id): ?array
    {
        $sql = "SELECT * FROM products WHERE id = :id";
        $params = [':id' => $id];
        $result = self::query($sql, $params);
        return $result[0] ?? null;
    }

    /**
     * カテゴリを指定して商品を取得する (Read)
     * @param string $category カテゴリ名
     * @return array 商品データの配列
     */
    public static function getProductsByCategory(string $category): array
    {
        $sql = "SELECT * FROM products WHERE category_id = :category ORDER BY created_at DESC";
        $params = [':category' => $category];
        return self::query($sql, $params);
    }

    /**
     * 新しい商品をデータベースに挿入する (Create)
     * @param array $data 挿入する商品データ
     * @return int 影響を受けた行数
     */
    public static function addProduct(array $data): int
    {
        // データベースのカラム名を定義
        $columns = ['name', 'description', 'price', 'image_url', 'category_id', 'cpu', 'gpu', 'ram', 'storage', 'affiliate_link'];
        
        // フォームから送信されたデータに存在するカラムのみをフィルタリング
        $insert_columns = array_intersect(array_keys($data), $columns);
        $placeholders = array_map(function($col) {
            return ':' . $col;
        }, $insert_columns);
        
        $sql = "INSERT INTO products (" . implode(', ', $insert_columns) . ") VALUES (" . implode(', ', $placeholders) . ")";
        
        $params = [];
        foreach ($insert_columns as $col) {
            $params[':' . $col] = $data[$col];
        }

        return self::execute($sql, $params);
    }
    
    /**
     * 既存の商品をデータベースで更新する (Update)
     * @param int $id 更新対象の商品ID
     * @param array $data 更新する商品データ
     * @return int 影響を受けた行数
     */
    public static function updateProduct(int $id, array $data): int
    {
        // 更新するカラムと値を動的に構築
        $set_clause = [];
        $params = [':id' => $id];

        // データベースのカラム名を定義
        $valid_columns = ['name', 'description', 'price', 'image_url', 'category_id', 'cpu', 'gpu', 'ram', 'storage', 'affiliate_link'];

        foreach ($data as $key => $value) {
            // `$data` 配列に存在し、かつ有効なカラム名のみを処理
            if (in_array($key, $valid_columns)) {
                $set_clause[] = "{$key} = :{$key}";
                $params[":{$key}"] = $value;
            }
        }

        // 更新するデータがない場合は処理を中断
        if (empty($set_clause)) {
            return 0;
        }

        $sql = "UPDATE products SET " . implode(', ', $set_clause) . " WHERE id = :id";
        return self::execute($sql, $params);
    }

    /**
     * IDを指定して商品をデータベースから削除する (Delete)
     * @param int $id 削除する商品ID
     * @return int 影響を受けた行数
     */
    public static function deleteProduct(int $id): int
    {
        $sql = "DELETE FROM products WHERE id = :id";
        $params = [':id' => $id];
        return self::execute($sql, $params);
    }
}
