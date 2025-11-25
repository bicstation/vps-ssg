<h1 class="mb-4"><?php echo htmlspecialchars($page_heading ?? '見出し'); ?></h1>
<p><?php echo htmlspecialchars($page_message ?? 'メッセージ'); ?></p>

<div class="row">
    <?php if (!empty($products)): ?>
        <?php foreach ($products as $product): ?>
            <div class="col-md-4 mb-4">
                <div class="card h-100 shadow-sm">
                    <?php if (!empty($product['image_url'])): ?>
                        <img src="<?php echo htmlspecialchars($product['image_url']); ?>" class="card-img-top" alt="<?php echo htmlspecialchars($product['name']); ?>">
                    <?php else: ?>
                        <img src="https://via.placeholder.com/300x200?text=No+Image" class="card-img-top" alt="画像なし">
                    <?php endif; ?>
                    <div class="card-body d-flex flex-column">
                        <h5 class="card-title text-primary"><?php echo htmlspecialchars($product['name']); ?></h5>
                        <p class="card-text text-muted small mb-2">
                            CPU: <?php echo htmlspecialchars($product['cpu'] ?? 'N/A'); ?><br>
                            RAM: <?php echo htmlspecialchars($product['ram'] ?? 'N/A'); ?><br>
                            ストレージ: <?php echo htmlspecialchars($product['storage'] ?? 'N/A'); ?>
                        </p>
                        <p class="card-text flex-grow-1"><?php echo nl2br(htmlspecialchars(mb_substr($product['description'] ?? '', 0, 100))) . (mb_strlen($product['description'] ?? '') > 100 ? '...' : ''); ?></p>
                        <div class="mt-auto">
                            <h4 class="text-danger mb-3">¥<?php echo number_format($product['price'] ?? 0); ?></h4>
                            <?php if (!empty($product['affiliate_link'])): ?>
                                <a href="<?php echo htmlspecialchars($product['affiliate_link']); ?>" target="_blank" rel="nofollow noopener" class="btn btn-success btn-block w-100">
                                    <i class="fas fa-shopping-cart me-1"></i> 今すぐ購入
                                </a>
                            <?php else: ?>
                                <button class="btn btn-outline-secondary btn-block w-100" disabled>購入リンクなし</button>
                            <?php endif; ?>
                            <a href="/products/show?id=<?php echo htmlspecialchars($product['id']); ?>" class="btn btn-outline-primary btn-sm mt-2 w-100">詳細を見る <i class="fas fa-angle-right"></i></a>
                        </div>
                    </div>
                </div>
            </div>
        <?php endforeach; ?>
    <?php else: ?>
        <div class="col-12">
            <div class="alert alert-warning" role="alert">
                現在、表示できる商品がありません。
            </div>
        </div>
    <?php endif; ?>
</div>

<p class="mt-4">より多くの商品が追加される予定です。</p>
<a href="/" class="btn btn-secondary mt-3">ホームに戻る</a>