<?php
// public_html/app/Views/dashboard/index.php

// ログインユーザーのセッション情報を取得
$username = $_SESSION['username'] ?? 'ゲスト';
$userRole = $_SESSION['user_role'] ?? 'user';
?>

<div class="jumbotron bg-light p-5 rounded-3 mb-4">
    <h1 class="display-4 text-primary"><i class="fas fa-user-circle me-3"></i>ようこそ、<?php echo htmlspecialchars($username); ?>さん！</h1>
    <p class="lead">ここは一般ユーザー向けのダッシュボードです。</p>
    <hr class="my-4">
    <p>あなたの購入履歴や、登録情報、お気に入り商品などを表示する予定です。</p>
    <a class="btn btn-info btn-lg text-white" href="/products" role="button"><i class="fas fa-boxes me-2"></i>商品一覧を見る</a>
    <a class="btn btn-secondary btn-lg" href="/logout" role="button"><i class="fas fa-sign-out-alt me-2"></i>ログアウト</a>
    
    <!-- 管理者権限を持つユーザーにのみ表示 -->
    <?php if ($userRole === 'admin'): ?>
        <a class="btn btn-primary btn-lg mt-3" href="/admin/dashboard" role="button"><i class="fas fa-user-shield me-2"></i>管理者ダッシュボードへ</a>
        <a class="btn btn-success btn-lg mt-3" href="/admin/categories" role="button"><i class="fas fa-list-alt me-2"></i>カテゴリ管理へ</a>
    <?php endif; ?>
</div>

<div class="row">
    <div class="col-md-6 mb-4">
        <div class="card shadow-sm h-100">
            <div class="card-header bg-info text-white">
                <i class="fas fa-history me-2"></i>最近の購入履歴
            </div>
            <div class="card-body">
                <p class="card-text">購入履歴がここに表示されます。</p>
                <ul class="list-group list-group-flush">
                    <li class="list-group-item">商品A - ¥120,000 (2025/07/20)</li>
                    <li class="list-group-item">商品B - ¥85,000 (2025/07/15)</li>
                </ul>
                <a href="#" class="btn btn-link mt-3"><i class="fas fa-arrow-right me-1"></i>全ての購入履歴を見る</a>
            </div>
        </div>
    </div>
    <div class="col-md-6 mb-4">
        <div class="card shadow-sm h-100">
            <div class="card-header bg-warning text-dark">
                <i class="fas fa-cogs me-2"></i>アカウント設定
            </div>
            <div class="card-body">
                <p class="card-text">登録情報を変更したり、パスワードを更新できます。</p>
                <ul class="list-group list-group-flush">
                    <li class="list-group-item">ユーザー名: <?php echo htmlspecialchars($username); ?></li>
                    <li class="list-group-item">メールアドレス: <?php echo htmlspecialchars($_SESSION['user_email'] ?? '未設定'); ?></li>
                    <li class="list-group-item">権限: <?php echo htmlspecialchars($userRole); ?></li>
                </ul>
                <a href="#" class="btn btn-link mt-3"><i class="fas fa-edit me-1"></i>プロフィールを編集</a>
            </div>
        </div>
    </div>
</div>
