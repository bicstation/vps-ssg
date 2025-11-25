<?php
// app/Views/layouts/default.php

// 管理者ページかどうかを判定する関数（例）
// 実際には、ルーティングやURLパスなどで判定します。
function is_admin_page()
{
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
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet" xintegrity="sha384-QWTKZyjpPEjISv5WaRU9OFeRpok6YctnYmDr5pNlyT2bRjXh0JMhjY6hW+ALEwIH" crossorigin="anonymous">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css" xintegrity="sha512-SnH5WK+bZxgPHs44uWIX+LLJAJ9/2PkPKZ5QiAj6Ta86w+fsb2TkcmfRyVX3pBnMFcV7oQPJkl9QevSCWr3W6A==" crossorigin="anonymous" referrerpolicy="no-referrer" />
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

            /* メインコンテンツの調整 */
            .content-wrapper {
                margin-left: 250px;
                transition: all 0.3s;
                padding-top: 20px;
            }

            .main-content-admin {
                margin-left: 250px;
            }

            /* モバイル対応 */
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
                                            <li><a class="dropdown-item" href="/profile"><i class="fas fa-address-card me-1"></i> プロフィール</a></li>
                                            <li><a class="dropdown-item" href="/mypage"><i class="fas fa-cog me-1"></i> マイページ</a></li>
                                            <li><a class="dropdown-item" href="/comments"><i class="fas fa-comments me-1"></i> コメント</a></li>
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
        <?php else: // 管理者ページの場合 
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
                            <a href="/admin/products" class="nav-link <?php echo (strpos($_SERVER['REQUEST_URI'], '/admin/banners') !== false) ? 'active' : ''; ?>">
                                <i class="fas fa-image me-2"></i>商品管理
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
            <!-- 管理者ページ用のヘッダー -->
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
        <?php endif; ?>

        <main class="<?php echo $isAdmin ? 'main-content-admin' : 'flex-grow-1 py-4'; ?>">
            <?php if (!$isAdmin): ?>
                <div class="container">
                    <div class="row">
                        <div class="col-md-3">
                            <div class="card">
                                <div class="card-header">
                                    <i class="fas fa-bars me-2"></i>メニュー
                                </div>
                                <div class="card-body p-0">
                                    <div class="accordion accordion-flush" id="sidebarAccordion">
                                        <div class="accordion-item">
                                            <h2 class="accordion-header" id="flush-headingOne">
                                                <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#flush-collapseOne" aria-expanded="false" aria-controls="flush-collapseOne">
                                                    <i class="fas fa-microchip me-2"></i>CPUで選ぶ
                                                </button>
                                            </h2>
                                            <div id="flush-collapseOne" class="accordion-collapse collapse" aria-labelledby="flush-headingOne" data-bs-parent="#sidebarAccordion">
                                                <div class="accordion-body p-0">
                                                    <ul class="list-group list-group-flush">
                                                        <li class="list-group-item"><a href="/products?cpu=intel" class="text-decoration-none">Intel Core i</a></li>
                                                        <li class="list-group-item"><a href="/products?cpu=amd" class="text-decoration-none">AMD Ryzen</a></li>
                                                    </ul>
                                                </div>
                                            </div>
                                        </div>
                                        <div class="accordion-item">
                                            <h2 class="accordion-header" id="flush-headingTwo">
                                                <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#flush-collapseTwo" aria-expanded="false" aria-controls="flush-collapseTwo">
                                                    <i class="fas fa-laptop-code me-2"></i>用途で選ぶ
                                                </button>
                                            </h2>
                                            <div id="flush-collapseTwo" class="accordion-collapse collapse" aria-labelledby="flush-headingTwo" data-bs-parent="#sidebarAccordion">
                                                <div class="accordion-body p-0">
                                                    <ul class="list-group list-group-flush">
                                                        <li class="list-group-item"><a href="/products?use=gaming" class="text-decoration-none">ゲーミング</a></li>
                                                        <li class="list-group-item"><a href="/products?use=business" class="text-decoration-none">ビジネス・事務</a></li>
                                                        <li class="list-group-item"><a href="/products?use=creator" class="text-decoration-none">クリエイティブ</a></li>
                                                    </ul>
                                                </div>
                                            </div>
                                        </div>
                                        <div class="accordion-item">
                                            <h2 class="accordion-header" id="flush-headingThree">
                                                <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#flush-collapseThree" aria-expanded="false" aria-controls="flush-collapseThree">
                                                    <i class="fas fa-yen-sign me-2"></i>価格帯で選ぶ
                                                </button>
                                            </h2>
                                            <div id="flush-collapseThree" class="accordion-collapse collapse" aria-labelledby="flush-headingThree" data-bs-parent="#sidebarAccordion">
                                                <div class="accordion-body p-0">
                                                    <ul class="list-group list-group-flush">
                                                        <li class="list-group-item"><a href="/products?price=low" class="text-decoration-none">〜10万円</a></li>
                                                        <li class="list-group-item"><a href="/products?price=mid" class="text-decoration-none">10万円〜20万円</a></li>
                                                        <li class="list-group-item"><a href="/products?price=high" class="text-decoration-none">20万円〜</a></li>
                                                    </ul>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <div class="col-md-9">
                            <?php echo $content; ?>
                        </div>
                    </div>
                </div>
            <?php else: ?>
                <div class="container-fluid">
                    <?php echo $content; ?>
                </div>
            <?php endif; ?>
        </main>

        <footer class="bg-dark text-white-50 py-4 mt-auto">
            <div class="container">
                <div class="row">
                    <div class="col-md-4 mb-3 mb-md-0">
                        <h5><i class="fas fa-info-circle me-2"></i>ビックステーションについて</h5>
                        <p>このサイトは、レンタルサーバーで学ぶ自作MVCフレームワークのデモンストレーションとして、パソコンのアフィリエイトコンテンツを提供しています。</p>
                        <ul class="list-unstyled">
                            <li><a href="#" class="text-white-50 text-decoration-none"><i class="fas fa-sitemap me-1"></i>サイトマップ</a></li>
                            <li><a href="#" class="text-white-50 text-decoration-none"><i class="fas fa-shield-alt me-1"></i>プライバシーポリシー</a></li>
                        </ul>
                    </div>
                    <div class="col-md-4 mb-3 mb-md-0">
                        <h5><i class="fas fa-th-list me-2"></i>カテゴリー</h5>
                        <ul class="list-unstyled">
                            <li><a href="/products?category=gaming" class="text-white-50 text-decoration-none"><i class="fas fa-gamepad me-1"></i>ゲーミングPC</a></li>
                            <li><a href="/products?category=business" class="text-white-50 text-decoration-none"><i class="fas fa-briefcase me-1"></i>ビジネスPC</a></li>
                            <li><a href="/products?category=creator" class="text-white-50 text-decoration-none"><i class="fas fa-paint-brush me-1"></i>クリエイターPC</a></li>
                            <li><a href="/products" class="text-white-50 text-decoration-none"><i class="fas fa-box-open me-1"></i>全商品を見る</a></li>
                        </ul>
                    </div>
                    <div class="col-md-4">
                        <h5><i class="fas fa-headset me-2"></i>お問い合わせ</h5>
                        <ul class="list-unstyled">
                            <li><i class="fas fa-at me-1"></i>メール: info@example.com</li>
                            <li><i class="fas fa-phone me-1"></i>電話: 012-345-6789</li>
                            <li><i class="fas fa-clock me-1"></i>営業時間: 平日 9:00 - 17:00</li>
                        </ul>
                        <p class="mb-0"><i class="fas fa-copyright me-1"></i> <?php echo date('Y'); ?> ビックステーションPC. All rights reserved.</p>
                    </div>
                </div>
            </div>
        </footer>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js" xintegrity="sha384-YvpcrYf0tY3lHB60NNkmXc5s9fDVZLESaAA55NDzOxhy9GkcIdslK1eN7N6jIeHz" crossorigin="anonymous"></script>
    <script src="/js/script.js"></script>
</body>

</html>