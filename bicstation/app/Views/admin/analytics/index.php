<?php
// App/Views/admin/analytics/index.php
?>

<div class="container mt-5">
    <h1 class="mb-4">簡易アクセス解析</h1>
    <div class="card text-center p-4">
        <div class="card-body">
            <h5 class="card-title">総アクセス数</h5>
            <p class="display-4 fw-bold"><?= htmlspecialchars($totalViews) ?></p>
            <p class="card-text text-muted">データベースに記録された全件数です。</p>
        </div>
    </div>
    <a href="/admin" class="btn btn-secondary mt-3">
        <i class="fas fa-arrow-left me-2"></i>管理画面に戻る
    </a>
</div>