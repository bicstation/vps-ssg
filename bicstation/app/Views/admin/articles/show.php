<?php
// app/Views/admin/articles/show.php
?>

<div class="container mt-5">
    <h1 class="mb-4">記事詳細</h1>
    <div class="card">
        <div class="card-body">
            <h5 class="card-title"><?= htmlspecialchars($article['title']) ?></h5>
            <h6 class="card-subtitle mb-2 text-muted">カテゴリ: <?= htmlspecialchars($article['category_name'] ?? '未分類') ?></h6>
            <h6 class="card-subtitle mb-2 text-muted">作成日時: <?= htmlspecialchars($article['created_at']) ?></h6>
            <p class="card-text mt-4"><?= nl2br(htmlspecialchars($article['body'])) ?></p>
        </div>
    </div>
    
    <a href="/admin/articles" class="btn btn-secondary mt-3">
        <i class="fas fa-arrow-left me-2"></i>一覧に戻る
    </a>
</div>