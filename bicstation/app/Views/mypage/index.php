<?php
// public_html/app/Views/mypage/index.php

// セッションからユーザー情報を取得
$username = $_SESSION['username'] ?? 'ゲスト';
$email = $_SESSION['email'] ?? '情報なし';
$role = $_SESSION['user_role'] ?? '一般ユーザー';
?>

<h1 class="mb-4">マイページ</h1>
<p class="lead">ようこそ、<?php echo htmlspecialchars($username); ?>さん！</p>

<div class="row">
    <div class="col-md-8">
        <div class="card mb-4 shadow-sm">
            <div class="card-header bg-primary text-white">
                <h5 class="mb-0">アカウント情報</h5>
            </div>
            <div class="card-body">
                <dl class="row">
                    <dt class="col-sm-3">ユーザー名:</dt>
                    <dd class="col-sm-9"><?php echo htmlspecialchars($username); ?></dd>

                    <dt class="col-sm-3">メールアドレス:</dt>
                    <dd class="col-sm-9"><?php echo htmlspecialchars($email); ?></dd>

                    <dt class="col-sm-3">権限:</dt>
                    <dd class="col-sm-9"><?php echo htmlspecialchars($role); ?></dd>
                </dl>
            </div>
        </div>

        <div class="card shadow-sm">
            <div class="card-header bg-success text-white">
                <h5 class="mb-0">機能メニュー</h5>
            </div>
            <div class="list-group list-group-flush">
                <a href="/mypage/profile" class="list-group-item list-group-item-action">
                    <i class="fas fa-user-edit me-2"></i> プロフィールを編集する
                </a>
                <a href="/mypage/comments" class="list-group-item list-group-item-action">
                    <i class="fas fa-comments me-2"></i> コメント履歴を見る
                </a>
                <a href="/logout" class="list-group-item list-group-item-action text-danger">
                    <i class="fas fa-sign-out-alt me-2"></i> ログアウト
                </a>
            </div>
        </div>
    </div>
    <div class="col-md-4">
        <div class="card shadow-sm">
            <div class="card-header bg-info text-white">
                <h5 class="mb-0">お知らせ</h5>
            </div>
            <div class="card-body">
                <p class="card-text">最新のPC情報やキャンペーン情報はメールでお知らせします。登録情報をご確認ください。</p>
            </div>
        </div>
    </div>
</div>