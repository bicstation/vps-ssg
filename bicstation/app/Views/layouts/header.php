<?php
// app/Views/layouts/header.php

// 管理者ページかどうかを判定する関数
function is_admin_page()
{
    // 実際には、ルーティングやURLパスなどで判定します。
    // 例: return strpos($_SERVER['REQUEST_URI'], '/admin') === 0;
    return strpos($_SERVER['REQUEST_URI'], '/admin') === 0;
}

$isAdmin = is_admin_page();
?>
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title><?php echo htmlspecialchars($title ?? 'PCアフィリエイトサイト'); ?></title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet" integrity="sha384-QWTKZyjpPEjISv5WaRU9OFeRpok6YctnYmDr5pNlyT2bRjXh0JMhjY6hW+ALEwIH" crossorigin="anonymous">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css" integrity="sha512-SnH5WK+bZxgPHs44uWIX+LLJAJ9/2PkPKZ5QiAj6Ta86w+fsb2TkcmfRyVX3pBnMFcV7oQPJkl9QevSCWr3W6A==" crossorigin="anonymous" referrerpolicy="no-referrer" />
    <link href="/css/style.css" rel="stylesheet">
    <?php if ($isAdmin): ?>
        <style>
            .sidebar {
                min-width: 250px;
                max-width: 250px;
                height: 100vh;
                position: fixed;
                top: 0;
                left: 0;
                background: #343a40;
                color: #fff;
                padding-top: 56px;
                transition: all 0.3s;
                z-index: 1030;
            }
            .sidebar .nav-link {
                padding: 1rem 1.5rem;
                color: #adb5bd;
                transition: color 0.3s, background-color 0.3s;
            }
            .sidebar .nav-link:hover,
            .sidebar .nav-link.active {
                background-color: #495057;
                color: #fff;
            }
            .sidebar .nav-link .fas {
                width: 20px;
                margin-right: 10px;
            }
            .content-wrapper {
                margin-left: 250px;
                transition: all 0.3s;
                padding-top: 20px;
            }
            .main-content-admin {
                margin-left: 250px;
            }
            @media (max-width: 768px) {
                .sidebar {
                    margin-left: -250px;
                }
                .sidebar.active {
                    margin-left: 0;
                }
                .main-content-admin {
                    margin-left: 0;
                }
            }
        </style>
    <?php endif; ?>
</head>
<body class="<?php echo $isAdmin ? 'admin-page' : ''; ?>">
    <div class="d-flex flex-column min-vh-100">
        <?php if (!$isAdmin): ?>
            <header>
                <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
                    <div class="container-fluid">
                        <a class="navbar-brand" href="/">
                            <i class="fas fa-desktop me-2"></i> ビックステーション
                        </a>
                        <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNavDropdown" aria-controls="navbarNavDropdown" aria-expanded="false" aria-label="Toggle navigation">
                            <span class="navbar-toggler-icon"></span>
                        </button>
                        <div class="collapse navbar-collapse" id="navbarNavDropdown">
                            <ul class="navbar-nav me-auto mb-2 mb-lg-0">
                                <li class="nav-item">
                                    <a class="nav-link active" aria-current="page" href="/"><i class="fas fa-home me-1"></i>ホーム</a>
                                </li>
                                <li class="nav-item dropdown">
                                    <a class="nav-link dropdown-toggle" href="#" id="navbarDropdownMenuLink" role="button" data-bs-toggle="dropdown" aria-expanded="false">
                                        <i class="fas fa-boxes me-1"></i>カテゴリー
                                    </a>
                                    <ul class="dropdown-menu" aria-labelledby="navbarDropdownMenuLink">
                                        <li><a class="dropdown-item" href="/products?category=gaming"><i class="fas fa-gamepad me-1"></i>ゲーミングPC</a></li>
                                        <li><a class="dropdown-item" href="/products?category=business"><i class="fas fa-briefcase me-1"></i>ビジネスPC</a></li>
                                        <li><a class="dropdown-item" href="/products?category=creator"><i class="fas fa-paint-brush me-1"></i>クリエイターPC</a></li>
                                        <li>
                                            <hr class="dropdown-divider">
                                        </li>
                                        <li><a class="dropdown-item" href="/products"><i class="fas fa-list me-1"></i>全商品</a></li>
                                    </ul>
                                </li>
                                <li class="nav-item">
                                    <a class="nav-link" href="#"><i class="fas fa-envelope me-1"></i>お問い合わせ</a>
                                </li>
                            </ul>
                            <form class="me-2 mb-0" action="/search" method="GET">
                                <div class="input-group">
                                    <input class="form-control" type="search" placeholder="検索" aria-label="Search" name="q">
                                    <button class="btn btn-outline-success" type="submit"><i class="fas fa-search"></i></button>
                                </div>
                            </form>
                            <ul class="navbar-nav">
                                <?php if (isset($_SESSION['user_id'])): ?>
                                    <li class="nav-item dropdown">
                                        <a class="nav-link dropdown-toggle" href="#" id="userDropdown" role="button" data-bs-toggle="dropdown" aria-expanded="false">
                                            <i class="fas fa-user-circle me-1"></i> <?php echo htmlspecialchars($_SESSION['username'] ?? 'マイアカウント'); ?>
                                        </a>
                                        <ul class="dropdown-menu dropdown-menu-end" aria-labelledby="userDropdown">
                                            <?php if (isset($_SESSION['user_role']) && $_SESSION['user_role'] === 'admin'): ?>
                                                <li><a class="dropdown-item" href="/admin/dashboard"><i class="fas fa-user-shield me-1"></i> 管理者ダッシュボード</a></li>
                                            <?php endif; ?>
                                            <li><a class="dropdown-item" href="/mypage/profile"><i class="fas fa-address-card me-1"></i> プロフィール</a></li>
                                            <li><a class="dropdown-item" href="/mypage"><i class="fas fa-cog me-1"></i> マイページ</a></li>
                                            <li><a class="dropdown-item" href="/mypage/comments"><i class="fas fa-comments me-1"></i> コメント</a></li>
                                            <li>
                                                <hr class="dropdown-divider">
                                            </li>
                                            <li><a class="dropdown-item" href="/logout"><i class="fas fa-sign-out-alt me-1"></i> ログアウト</a></li>
                                        </ul>
                                    </li>
                                <?php else: ?>
                                    <li class="nav-item">
                                        <a class="nav-link" href="/login"><i class="fas fa-sign-in-alt me-1"></i>ログイン</a>
                                    </li>
                                    <li class="nav-item">
                                        <a class="nav-link" href="/register"><i class="fas fa-user-plus me-1"></i>新規登録</a>
                                    </li>
                                <?php endif; ?>
                            </ul>
                        </div>
                    </div>
                </nav>
            </header>
        <?php endif; ?>
        <main class="<?php echo $isAdmin ? 'main-content-admin' : 'flex-grow-1 py-4'; ?>"></main>