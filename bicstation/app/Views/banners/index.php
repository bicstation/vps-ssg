<h1 class="mb-4"><?php echo htmlspecialchars($page_heading ?? '見出し'); ?></h1>
<p><?php echo htmlspecialchars($page_message ?? 'メッセージ'); ?></p>

<div class="row row-cols-1 row-cols-md-2 row-cols-lg-4 g-4">
    <?php if (!empty($banners)): ?>
        <?php foreach ($banners as $banner): ?>
            <div class="col">
                <div class="card h-100 shadow-sm border-0 rounded-3 overflow-hidden">
                    <?php if (!empty($banner['image_url'])): ?>
                        <img src="<?php echo htmlspecialchars($banner['image_url']); ?>" class="card-img-top" alt="<?php echo htmlspecialchars($banner['name']); ?>">
                    <?php else: ?>
                        <img src="https://via.placeholder.com/600x400?text=No+Image" class="card-img-top" alt="画像なし">
                    <?php endif; ?>
                    <div class="card-body d-flex flex-column p-4">
                        <h5 class="card-title text-primary fw-bold mb-2">
                            <?php echo htmlspecialchars($banner['name']); ?>
                        </h5>
                        <?php if (!empty($banner['description'])): ?>
                            <p class="card-text text-muted small flex-grow-1 mb-3">
                                <?php echo nl2br(htmlspecialchars(mb_substr($banner['description'], 0, 100))) . (mb_strlen($banner['description']) > 100 ? '...' : ''); ?>
                            </p>
                        <?php endif; ?>
                        <div class="mt-auto d-flex flex-column gap-2">
                            <?php if (!empty($banner['link_url'])): ?>
                                <a href="<?php echo htmlspecialchars($banner['link_url']); ?>" target="_blank" rel="nofollow noopener" class="btn btn-success btn-lg w-100 fw-bold">
                                    <i class="fas fa-external-link-alt me-2"></i>詳細を見る
                                </a>
                            <?php else: ?>
                                <button class="btn btn-outline-secondary w-100" disabled>リンクなし</button>
                            <?php endif; ?>
                            <a href="/banners/show?id=<?php echo htmlspecialchars($banner['id']); ?>" class="btn btn-outline-primary btn-sm w-100">
                                <i class="fas fa-info-circle me-1"></i> もっと詳しく
                            </a>
                        </div>
                    </div>
                </div>
            </div>
        <?php endforeach; ?>
    <?php else: ?>
        <div class="col-12">
            <div class="alert alert-info text-center py-5" role="alert">
                <p class="lead mb-0">現在、バナー情報はありません。</p>
                <a href="/" class="btn btn-primary btn-sm mt-3">ホームに戻る</a>
            </div>
        </div>
    <?php endif; ?>
</div>

<p class="mt-4">より多くのバナーが追加される予定です。</p>
<a href="/" class="btn btn-secondary mt-3">ホームに戻る</a>