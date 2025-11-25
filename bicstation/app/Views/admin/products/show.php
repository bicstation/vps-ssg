<?php
// public_html/app/Views/admin/products/show.php
// 管理者向け商品詳細ページ
// このページは、データベースから取得した単一の商品の詳細情報を表示します。
// 管理者はこのページから商品の編集や削除ができます。
?>

<h1 class="mb-4 text-primary">商品詳細</h1>

<?php if (!empty($product)): ?>
    <div class="card shadow-sm mb-4">
        <div class="card-header bg-primary text-white">
            <h5 class="mb-0"><?php echo htmlspecialchars($product['name'] ?? '商品名'); ?></h5>
        </div>
        <div class="card-body">
            <div class="row">
                <div class="col-md-5 mb-3">
                    <?php if (!empty($product['image_url'])): ?>
                        <img src="<?php echo $product['image_url']; ?>" class="img-fluid rounded" alt="<?php echo htmlspecialchars($product['name']); ?>">
                    <?php else: ?>
                        <img src="https://via.placeholder.com/600x400?text=No+Image" class="img-fluid rounded" alt="画像なし">
                    <?php endif; ?>
                </div>
                <div class="col-md-7">
                    <h4 class="mb-3">基本情報</h4>
                    <ul class="list-group list-group-flush mb-4">
                        <li class="list-group-item d-flex justify-content-between align-items-center">
                            ID: <span><?php echo htmlspecialchars($product['id'] ?? 'N/A'); ?></span>
                        </li>
                        <li class="list-group-item d-flex justify-content-between align-items-center">
                            価格: <span>¥<?php echo number_format($product['price'] ?? 0); ?></span>
                        </li>
                        <li class="list-group-item">
                            <h6 class="mt-2 mb-1">商品説明:</h6>
                            <p class="text-muted"><?php echo nl2br(htmlspecialchars($product['description'] ?? '商品の説明がありません。')); ?></p>
                        </li>
                        <li class="list-group-item d-flex justify-content-between align-items-center">
                            画像URL: <span class="text-truncate" style="max-width: 60%;"><?php echo htmlspecialchars($product['image_url'] ?? 'N/A'); ?></span>
                        </li>
                        <li class="list-group-item d-flex justify-content-between align-items-center">
                            アフィリエイトリンク: <span class="text-truncate" style="max-width: 60%;"><?php echo htmlspecialchars($product['affiliate_link'] ?? 'N/A'); ?></span>
                        </li>
                    </ul>

                    <h4 class="mb-3">主要スペック</h4>
                    <ul class="list-group list-group-flush mb-4">
                        <li class="list-group-item d-flex justify-content-between align-items-center">
                            <i class="fas fa-microchip me-2 text-info"></i> CPU
                            <span><?php echo htmlspecialchars($product['cpu'] ?? 'N/A'); ?></span>
                        </li>
                        <li class="list-group-item d-flex justify-content-between align-items-center">
                            <i class="fas fa-memory me-2 text-warning"></i> メモリ (RAM)
                            <span><?php echo htmlspecialchars($product['ram'] ?? 'N/A'); ?></span>
                        </li>
                        <li class="list-group-item d-flex justify-content-between align-items-center">
                            <i class="fas fa-hdd me-2 text-success"></i> ストレージ
                            <span><?php echo htmlspecialchars($product['storage'] ?? 'N/A'); ?></span>
                        </li>
                        <li class="list-group-item d-flex justify-content-between align-items-center">
                            <i class="fas fa-grip-vertical me-2 text-danger"></i> GPU
                            <span><?php echo htmlspecialchars($product['gpu'] ?? 'N/A'); ?></span>
                        </li>
                        <li class="list-group-item d-flex justify-content-between align-items-center">
                            <i class="fas fa-tag me-2 text-secondary"></i> カテゴリ
                            <span><?php echo htmlspecialchars($product['category'] ?? 'N/A'); ?></span>
                        </li>
                    </ul>

                    <div class="d-flex justify-content-start mb-3">
                        <a href="/admin/products/edit?id=<?php echo htmlspecialchars($product['id']); ?>" class="btn btn-warning me-2"><i class="fas fa-edit me-2"></i>編集</a>
                        <form action="/admin/products/destroy" method="POST" class="d-inline">
                            <input type="hidden" name="id" value="<?php echo htmlspecialchars($product['id']); ?>">
                            <button type="submit" class="btn btn-danger" onclick="return confirm('本当にこの商品を削除しますか？');"><i class="fas fa-trash-alt me-2"></i>削除</button>
                        </form>
                    </div>
                </div>
            </div>
        </div>
    </div>
    <a href="/admin/products" class="btn btn-outline-primary"><i class="fas fa-arrow-left me-2"></i> 商品管理一覧に戻る</a>

<?php else: ?>
    <div class="alert alert-danger" role="alert">
        指定された商品が見つかりません。
    </div>
    <a href="/admin/products" class="btn btn-secondary"><i class="fas fa-arrow-left me-2"></i> 商品管理一覧に戻る</a>
<?php endif; ?>
