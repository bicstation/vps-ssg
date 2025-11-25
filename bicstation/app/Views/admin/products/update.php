<?php
// public_html/app/Controllers/admin/products/update.php
// 管理者向け商品更新処理

// 実際のアプリケーションでは、このファイルはコントローラーとして機能します。
// ここでは、説明のために簡略化した処理を直接記述します。

// データベース接続設定（ここでは省略）
// require_once 'database.php';

// POSTデータが送信されたか確認
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    // 送信されたフォームデータを受け取る
    // このキー名がedit.phpの<input>タグのname属性と完全に一致している必要があります
    $id = $_POST['id'] ?? null;
    $name = $_POST['name'] ?? '';
    $description = $_POST['description'] ?? '';
    $price = $_POST['price'] ?? 0;
    $image_url = $_POST['image_url'] ?? '';
    $affiliate_link = $_POST['affiliate_link'] ?? '';
    $cpu = $_POST['cpu'] ?? '';
    $ram = $_POST['ram'] ?? '';
    $storage = $_POST['storage'] ?? '';
    $gpu = $_POST['gpu'] ?? '';
    $category = $_POST['category'] ?? '';

    // IDが空の場合はエラー
    if (!$id) {
        // エラーメッセージを表示して処理を中断
        die("更新する商品IDが指定されていません。");
    }

    // データベースへの更新クエリ（実際のコードに置き換えてください）
    // ⚠️ 実際のコードではプリペアドステートメントを使用してSQLインジェクションを防ぐ必要があります
    // $sql = "UPDATE products SET
    //             name = ?,
    //             description = ?,
    //             price = ?,
    //             image_url = ?,
    //             affiliate_link = ?,
    //             cpu = ?,
    //             ram = ?,
    //             storage = ?,
    //             gpu = ?,
    //             category = ?,
    //             updated_at = NOW()
    //         WHERE id = ?";

    // ダミーのデータベース処理
    echo "<h1>更新処理が実行されました</h1>";
    echo "以下のデータでID: " . htmlspecialchars($id) . " の商品が更新されました。<br>";
    echo "<pre>";
    print_r([
        'id' => $id,
        'name' => $name,
        'description' => $description,
        'price' => $price,
        'image_url' => $image_url,
        'affiliate_link' => $affiliate_link,
        'cpu' => $cpu,
        'ram' => $ram,
        'storage' => $storage,
        'gpu' => $gpu,
        'category' => $category,
    ]);
    echo "</pre>";

    // 更新完了後に商品一覧ページへリダイレクト
    // header("Location: /admin/products");
    // exit();

} else {
    // POSTメソッド以外でアクセスされた場合
    echo "無効なリクエストです。";
}
