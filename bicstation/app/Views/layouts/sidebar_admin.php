<?php
// app/Views/layouts/sidebar_admin.php
?>
<div class="sidebar d-flex flex-column p-3">
    <div class="sticky-top">
        <h4 class="text-white text-center mt-3 mb-4">管理メニュー</h4>
        <ul class="nav nav-pills flex-column mb-auto">
            <li class="nav-item">
                <a href="/admin/dashboard" class="nav-link <?php echo (strpos($_SERVER['REQUEST_URI'], '/admin/dashboard') !== false) ? 'active' : ''; ?>">
                    <i class="fas fa-home me-2"></i>ダッシュボード
                </a>
            </li>
            <li class="nav-item">
                <a href="/admin/products" class="nav-link <?php echo (strpos($_SERVER['REQUEST_URI'], '/admin/products') !== false) ? 'active' : ''; ?>">
                    <i class="fas fa-laptop me-2"></i>商品管理
                </a>
            </li>
            <li class="nav-item">
                <a href="/admin/banners" class="nav-link <?php echo (strpos($_SERVER['REQUEST_URI'], '/admin/banners') !== false) ? 'active' : ''; ?>">
                    <i class="fas fa-image me-2"></i>バナー管理
                </a>
            </li>
            <li class="nav-item">
                <a href="/admin/articles" class="nav-link <?php echo (strpos($_SERVER['REQUEST_URI'], '/admin/articles') !== false) ? 'active' : ''; ?>">
                    <i class="fas fa-newspaper me-2"></i>記事管理
                </a>
            </li>
            <li class="nav-item">
                <a href="/admin/categories" class="nav-link <?php echo (strpos($_SERVER['REQUEST_URI'], '/admin/categories') !== false) ? 'active' : ''; ?>">
                    <i class="fas fa-sitemap me-2"></i>カテゴリ管理
                </a>
            </li>
            <li class="nav-item">
                <a href="/admin/users" class="nav-link <?php echo (strpos($_SERVER['REQUEST_URI'], '/admin/users') !== false) ? 'active' : ''; ?>">
                    <i class="fas fa-users me-2"></i>ユーザー管理
                </a>
            </li>
            <li class="nav-item">
                <a href="/admin/settings" class="nav-link <?php echo (strpos($_SERVER['REQUEST_URI'], '/admin/settings') !== false) ? 'active' : ''; ?>">
                    <i class="fas fa-cog me-2"></i>設定
                </a>
            </li>
        </ul>
        <hr>
        <div class="d-grid">
            <a href="/logout" class="btn btn-outline-danger">
                <i class="fas fa-sign-out-alt me-2"></i>ログアウト
            </a>
        </div>
    </div>
</div>

<header class="navbar navbar-dark bg-dark fixed-top">
    <div class="container-fluid">
        <button class="navbar-toggler" type="button" data-bs-toggle="offcanvas" data-bs-target="#offcanvasNavbar" aria-controls="offcanvasNavbar" aria-label="Toggle navigation">
            <span class="navbar-toggler-icon"></span>
        </button>
        <a class="navbar-brand d-none d-md-block" href="/admin/dashboard">
            <i class="fas fa-user-shield me-2"></i>管理ダッシュボード
        </a>
    </div>
</header>