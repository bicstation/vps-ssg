<?php
// public_html/app/Views/admin/products/edit.php
// 管理者向け商品編集ページ

// このページは、まずURLから商品IDを取得し、そのIDに対応する商品データを
// データベースから取得してフォームに表示します。

// 実際のアプリケーションでは、コントローラーがこの処理を行います。
// ここでは説明のために、簡略化したロジックを直接記述します。
// $product = null;
if (isset($_GET['id'])) {
    // データベースから商品を取得するモデルのメソッドを呼び出す想定
    // 例: $product = $productModel->find($_GET['id']);
    // 以下の配列は、取得したダミーデータです。
    // $dummyProducts = [
    //     1 => [
    //         'id' => 1,
    //         'name' => 'デスクトップPC',
    //         'description' => '最新の高性能デスクトップPCです。ゲーマーやクリエイター向け。',
    //         'price' => 180000,
    //         'image_url' => 'https://via.placeholder.com/600x400?text=PC',
    //         'affiliate_link' => 'https://affiliate.example.com/pc1',
    //         'cpu' => 'Intel Core i9-13900K',
    //         'ram' => '32GB DDR5',
    //         'storage' => '1TB SSD',
    //         'gpu' => 'NVIDIA GeForce RTX 4080',
    //         'category' => 'PC'
    //     ],
    //     // ... 他の商品データ
    // ];
    // $product = $dummyProducts[$_GET['id']] ?? null;
}

?>

<h1 class="mb-4 text-primary">商品編集</h1>

<?php if (!empty($product)): ?>
    <!-- フォームのmethodを"POST"に設定し、アクションを更新処理を行うURLに指定 -->
    <form action="/admin/products/update" method="POST">
        <!-- ユーザーに見えないが、更新対象のIDをサーバーに送信するために必須 -->
        <!-- name属性とvalue属性が正しく設定されていることを確認 -->
        <input type="hidden" name="id" value="<?php echo htmlspecialchars($product['id']); ?>">
        
        <div class="card shadow-sm mb-4">
            <div class="card-body">
                <!-- 商品名 -->
                <div class="mb-3">
                    <label for="name" class="form-label">商品名 <span class="text-danger">*</span></label>
                    <!-- name属性を"name"に設定し、valueに既存のデータを設定 -->
                    <input type="text" class="form-control" id="name" name="name" value="<?php echo htmlspecialchars($product['name']); ?>" required>
                </div>
                
                <!-- 価格 -->
                <div class="mb-3">
                    <label for="price" class="form-label">価格 (円) <span class="text-danger">*</span></label>
                    <!-- name属性を"price"に設定し、valueに既存のデータを設定 -->
                    <input type="number" class="form-control" id="price" name="price" value="<?php echo htmlspecialchars($product['price']); ?>" required>
                </div>

                <!-- 商品説明 -->
                <div class="mb-3">
                    <label for="description" class="form-label">商品説明</label>
                    <!-- name属性を"description"に設定し、既存のデータをテキストエリア内に設定 -->
                    <textarea class="form-control" id="description" name="description" rows="5"><?php echo htmlspecialchars($product['description']); ?></textarea>
                </div>
                
                <!-- 画像URL -->
                <div class="mb-3">
                    <label for="image_url" class="form-label">画像URL</label>
                    <!-- name属性を"image_url"に設定し、valueに既存のデータを設定 -->
                    <input type="url" class="form-control" id="image_url" name="image_url" value="<?php echo htmlspecialchars($product['image_url']); ?>">
                </div>

                <!-- アフィリエイトリンク -->
                <div class="mb-3">
                    <label for="affiliate_link" class="form-label">アフィリエイトリンク</label>
                    <!-- name属性を"affiliate_link"に設定し、valueに既存のデータを設定 -->
                    <input type="url" class="form-control" id="affiliate_link" name="affiliate_link" value="<?php echo htmlspecialchars($product['affiliate_link']); ?>">
                </div>
                
                <!-- その他のスペック（CPU, RAMなど）も同様にname属性を設定します -->
                <h4 class="mt-4 mb-3">主要スペック</h4>
                <div class="row">
                    <div class="col-md-6 mb-3">
                        <label for="cpu" class="form-label"><i class="fas fa-microchip me-2 text-info"></i>CPU</label>
                        <input type="text" class="form-control" id="cpu" name="cpu" value="<?php echo htmlspecialchars($product['cpu'] ?? ''); ?>">
                    </div>
                    <div class="col-md-6 mb-3">
                        <label for="ram" class="form-label"><i class="fas fa-memory me-2 text-warning"></i>メモリ (RAM)</label>
                        <input type="text" class="form-control" id="ram" name="ram" value="<?php echo htmlspecialchars($product['ram'] ?? ''); ?>">
                    </div>
                    <div class="col-md-6 mb-3">
                        <label for="storage" class="form-label"><i class="fas fa-hdd me-2 text-success"></i>ストレージ</label>
                        <input type="text" class="form-control" id="storage" name="storage" value="<?php echo htmlspecialchars($product['storage'] ?? ''); ?>">
                    </div>
                    <div class="col-md-6 mb-3">
                        <label for="gpu" class="form-label"><i class="fas fa-grip-vertical me-2 text-danger"></i>GPU</label>
                        <input type="text" class="form-control" id="gpu" name="gpu" value="<?php echo htmlspecialchars($product['gpu'] ?? ''); ?>">
                    </div>
                    <div class="col-md-6 mb-3">
                        <label for="category" class="form-label"><i class="fas fa-tag me-2 text-secondary"></i>カテゴリ</label>
                        <input type="text" class="form-control" id="category" name="category" value="<?php echo htmlspecialchars($product['category'] ?? ''); ?>">
                    </div>
                </div>
                
                <hr>

                <!-- 更新ボタン -->
                <button type="submit" class="btn btn-warning"><i class="fas fa-sync-alt me-2"></i>更新</button>
            </div>
        </div>
    </form>
    <a href="/admin/products" class="btn btn-secondary mt-3"><i class="fas fa-arrow-left me-2"></i> 商品管理一覧に戻る</a>

<?php else: ?>
    <div class="alert alert-danger" role="alert">
        指定された商品が見つかりません。
    </div>
    <a href="/admin/products" class="btn btn-secondary"><i class="fas fa-arrow-left me-2"></i> 商品管理一覧に戻る</a>
<?php endif; ?>
