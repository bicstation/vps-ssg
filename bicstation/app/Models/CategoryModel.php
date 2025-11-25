<?php

// app/Models/CategoryModel.php

namespace App\Models;

/**
 * カテゴリ関連のデータ操作を担うモデル
 */
class CategoryModel extends Model
{
    // このモデルが categories テーブルに関連付けられていることを示す
    protected static $tableName = 'categories';

    /**
     * 指定されたタイプのカテゴリ一覧を取得する
     *
     * @param string $type カテゴリのタイプ（'article', 'product'など）
     * @return array カテゴリの配列
     */

    public function getCategoriesByType(string $type): array
    {
        // categoriesテーブルを自己結合（Self-Join）して、親カテゴリ名も一緒に取得するようにしました。
        // 親カテゴリ名には `parent_name` という別名をつけます。
        $sql = "
            SELECT
                c.id, c.name, c.slug, c.parent_id, parent.name AS parent_name
            FROM
                categories AS c
            JOIN
                category_classifications AS cc
            ON
                c.id = cc.category_id
            LEFT JOIN
                categories AS parent
            ON
                c.parent_id = parent.id
            WHERE
                cc.type = ?
            ORDER BY
                c.name ASC
        ";

        // 親クラス（Model）の静的メソッド `query()` を呼び出す
        return static::query($sql, [$type]);
    }
}
