<?php
// public_html/app/Views/products/show.php
use App\Models\Comment;

// コメント対象のIDとタイプを取得
$commentableId = $product['id'] ?? null;
$commentableType = 'products'; // このページは商品なので 'products' を指定

// コメントを取得
if ($commentableId) {
    $comments = Comment::findByCommentable($commentableId, $commentableType);
} else {
    $comments = [];
}

// ユーザーがログインしているか確認
$isLoggedIn = isset($_SESSION['user_id']);
?>

<h1 class="mb-4 text-primary"><?php echo htmlspecialchars($product['name'] ?? '商品名'); ?></h1>

<div class="row">
    <div class="col-md-6 mb-4">
        <?php if (!empty($product['image_url'])): ?>
            <img src="<?php echo htmlspecialchars($product['image_url']); ?>" class="img-fluid rounded shadow-sm" alt="<?php echo htmlspecialchars($product['name']); ?>">
        <?php else: ?>
            <img src="https://via.placeholder.com/600x400?text=No+Image" class="img-fluid rounded shadow-sm" alt="画像なし">
        <?php endif; ?>
    </div>
    <div class="col-md-6 mb-4">
        <h3 class="mb-3">商品概要</h3>
        <p class="lead"><?php echo nl2br(htmlspecialchars($product['description'] ?? '商品の説明がありません。')); ?></p>
        <hr>
        <h2 class="text-danger mb-4">価格: ¥<?php echo number_format($product['price'] ?? 0); ?></h2>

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

        <?php if (!empty($product['affiliate_link'])): ?>
            <a href="<?php echo htmlspecialchars($product['affiliate_link']); ?>" target="_blank" rel="nofollow noopener" class="btn btn-success btn-lg w-100 py-3 mb-3 shadow">
                <i class="fas fa-external-link-alt me-2"></i> このPCを購入する！
            </a>
        <?php else: ?>
            <button class="btn btn-outline-secondary btn-lg w-100 py-3 mb-3" disabled>購入リンクなし</button>
        <?php endif; ?>

        <a href="/products" class="btn btn-outline-primary w-100"><i class="fas fa-arrow-left me-2"></i> 商品一覧に戻る</a>
    </div>
</div>

<div class="mt-5 pt-4 border-top">
    <h3>この商品に関するその他の情報</h3>
    <?php
    include __DIR__ . '/../comments/_form.php';
    ?>
    <p>ここに、商品のメリット、デメリット、レビュー、関連商品の紹介などの追加コンテンツを記述します。</p>
    <p>ユーザーが購入を決断するための、より詳細な情報や比較データなどを盛り込むと良いでしょう。</p>
</div>