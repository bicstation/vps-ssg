<?php
// public_html/app/Views/admin/dashboard.php

// ログインユーザーのセッション情報を取得
$username = $_SESSION['username'] ?? '管理者';
?>
<div class="container mt-5">
    <div class="jumbotron bg-dark text-white p-5 rounded-3 mb-4">
        <h1 class="display-4"><i class="fas fa-user-shield me-3"></i>管理者ダッシュボード</h1>
        <p class="lead">ようこそ、<?php echo htmlspecialchars($username); ?>さん！</p>
        <hr class="my-4 border-light">
        <p>ここではサイトの各種設定やユーザー管理、商品管理などが行えます。</p>
<a class="btn btn-info btn-lg text-white" href="/admin/products" role="button">
    <i class="fas fa-box-open me-2"></i>商品管理
</a>
<a class="btn btn-success btn-lg" href="/admin/articles" role="button">
    <i class="fas fa-newspaper me-2"></i>記事管理
</a>
<a class="btn btn-warning btn-lg text-dark" href="/admin/banners" role="button">
    <i class="fas fa-images me-2"></i>バナー管理
</a>
<a class="btn btn-info btn-lg text-white" href="/admin/categories" role="button">
    <i class="fas fa-list-alt me-2"></i>カテゴリ管理
</a>
<a class="btn btn-secondary btn-lg" href="/admin/users" role="button">
    <i class="fas fa-users-cog me-2"></i>ユーザー管理
</a>
<a class="btn btn-danger btn-lg" href="/logout" role="button">
    <i class="fas fa-sign-out-alt me-2"></i>ログアウト
</a>
    </div>

    <div class="row">
        <div class="col-md-4 mb-4">
            <div class="card text-center shadow-sm h-100">
                <div class="card-body">
                    <i class="fas fa-users fa-4x text-primary mb-3"></i>
                    <h5 class="card-title">ユーザー数</h5>
                    <p class="card-text display-5">XX</p> <a href="/admin/users" class="btn btn-outline-primary btn-sm"><i class="fas fa-eye me-1"></i>詳細を見る</a>
                </div>
            </div>
        </div>
        <div class="col-md-4 mb-4">
            <div class="card text-center shadow-sm h-100">
                <div class="card-body">
                    <i class="fas fa-box-open fa-4x text-success mb-3"></i>
                    <h5 class="card-title">商品数</h5>
                    <p class="card-text display-5">YY</p> <a href="/products" class="btn btn-outline-success btn-sm"><i class="fas fa-eye me-1"></i>詳細を見る</a>
                </div>
            </div>
        </div>
        <div class="col-md-4 mb-4">
            <div class="card text-center shadow-sm h-100">
                <div class="card-body">
                    <i class="fas fa-chart-line fa-4x text-info mb-3"></i>
                    <h5 class="card-title">アクセス解析</h5>
                    <p class="card-text display-5">ZZ</p> <a href="https://bicstation.com/admin/logs" class="btn btn-outline-info btn-sm"><i class="fas fa-eye me-1"></i>詳細を見る</a>
                </div>
            </div>
        </div>
    </div>
</div>