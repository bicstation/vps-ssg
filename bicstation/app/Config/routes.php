<?php
// public_html/app/Config/routes.php

// 名前空間を使用するため、use 文でクラスをインポートします
use Core\Router;
use App\Controllers\HomeController; // ホームコントローラ
use App\Controllers\AuthController; // 認証コントローラ
use App\Controllers\DashboardController; // ダッシュボードコントローラ
use App\Controllers\ProductsController; // 商品コントローラ
use App\Controllers\BannersController; // バナーコントローラ
use App\Controllers\AdminController; // 管理者コントローラ
use App\Controllers\UsersController; // ユーザーコントローラ
use App\Controllers\AdminBannersController; // 管理者用バナーコントローラ
use App\Controllers\AdminCategoriesController; // 管理者用カテゴリコントローラ
use App\Controllers\AdminUsersController; // 管理者用ユーザコントローラ
use App\Controllers\ArticlesController; // 記事コントローラをインポート
use App\Controllers\AdminArticlesController; // 管理者用記事コントローラをインポート
use App\Controllers\AdminProductsController; // 管理者用記事コントローラをインポート
use App\Controllers\CommentsController; // コメントコントローラをインポート

/**
 * ルート定義
 *
 * @param Router $router ルーターインスタンス
 */
function defineRoutes(Router $router)
{
    // ホームページ
    $router->addRoute('/', [HomeController::class, 'index'], 'GET');

    // --- 一般ユーザー向けルート (閲覧のみ) ---
    $router->addRoute('products', [ProductsController::class, 'index'], 'GET');
    $router->addRoute('products/show', [ProductsController::class, 'show'], 'GET');

    $router->addRoute('banners', [BannersController::class, 'index'], 'GET');
    $router->addRoute('banners/show', [BannersController::class, 'show'], 'GET');

    // マイページへのルーティング
    $router->addRoute('mypage', [UsersController::class, 'mypage'], 'GET');
    $router->addRoute('mypage/profile', [UsersController::class, 'profile'], 'GET');
    $router->addRoute('mypage/updateProfile', [UsersController::class, 'updateProfile'], 'POST');

    // コメント機能のルート
    $router->addRoute('comments/store', [CommentsController::class, 'store'], 'POST');

    // ユーザー自身のコメント管理ルート
    $router->addRoute('/mypage/comments', [UserCommentsController::class, 'index'], 'GET');
    $router->addRoute('/mypage/comments/edit/([0-9]+)', [UserCommentsController::class, 'edit'], 'GET');
    $router->addRoute('/mypage/comments/update/([0-9]+)', [UserCommentsController::class, 'update'], 'POST');
    $router->addRoute('/mypage/comments/destroy/([0-9]+)', [UserCommentsController::class, 'destroy'], 'POST');


    // --- 管理者向けルート (CRUD機能) ---
    // ★管理ページは /admin/products/ のようなプレフィックスを付けるのが一般的です★
    // ルート定義をより明確にするため、プレフィックスを付けています。
    // GETリクエストでフォームを表示
    $router->addRoute('admin/products/create', [AdminProductsController::class, 'create'], 'GET');
    $router->addRoute('admin/products/edit', [AdminProductsController::class, 'edit'], 'GET');

    // POSTリクエストでデータ操作を実行
    $router->addRoute('admin/products/store', [AdminProductsController::class, 'store'], 'POST');
    $router->addRoute('admin/products/update', [AdminProductsController::class, 'update'], 'POST');
    $router->addRoute('admin/products/destroy', [AdminProductsController::class, 'destroy'], 'POST');

    // 管理者用商品一覧と詳細ページのルートも追加
    $router->addRoute('admin/products', [AdminProductsController::class, 'index'], 'GET');
    $router->addRoute('admin/products/show', [AdminProductsController::class, 'show'], 'GET');


    // ユーザー認証関連のルート
    $router->addRoute('register', [AuthController::class, 'register'], 'GET');
    $router->addRoute('register', [AuthController::class, 'registerPost'], 'POST');

    $router->addRoute('login', [AuthController::class, 'login'], 'GET');
    $router->addRoute('login', [AuthController::class, 'loginPost'], 'POST');

    $router->addRoute('logout', [AuthController::class, 'logout'], 'GET');

    // 一般ユーザーダッシュボード (ログイン必須)
    $router->addRoute('dashboard', [DashboardController::class, 'index'], 'GET');

    // 管理者ダッシュボード (管理者権限とログイン必須)
    $router->addRoute('admin/dashboard', [AdminController::class, 'index'], 'GET');

    // バナー管理のためのCRUDルート
    $router->addRoute('/admin/banners', [AdminBannersController::class, 'index'], 'GET');
    $router->addRoute('/admin/banners/create', [AdminBannersController::class, 'create'], 'GET');
    $router->addRoute('/admin/banners/store', [AdminBannersController::class, 'store'], 'POST');
    $router->addRoute('admin/banners/edit/([0-9]+)', [AdminBannersController::class, 'edit'], 'GET');
    $router->addRoute('admin/banners/update/([0-9]+)', [AdminBannersController::class, 'update'], 'POST');
    $router->addRoute('admin/banners/destroy/([0-9]+)', [AdminBannersController::class, 'destroy'], 'POST');

    // カテゴリ管理のためのCRUDルート
    $router->addRoute('/admin/categories', [AdminCategoriesController::class, 'index'], 'GET');
    $router->addRoute('/admin/categories/create', [AdminCategoriesController::class, 'create'], 'GET');
    $router->addRoute('/admin/categories/store', [AdminCategoriesController::class, 'store'], 'POST');
    $router->addRoute('/admin/categories/edit/([0-9]+)', [AdminCategoriesController::class, 'edit'], 'GET');
    $router->addRoute('/admin/categories/update/([0-9]+)', [AdminCategoriesController::class, 'update'], 'POST');
    $router->addRoute('/admin/categories/destroy/([0-9]+)', [AdminCategoriesController::class, 'destroy'], 'POST');

    // ユーザー管理のためのCRUDルート
    $router->addRoute('/admin/users', [AdminUsersController::class, 'index'], 'GET');
    $router->addRoute('/admin/users/create', [AdminUsersController::class, 'create'], 'GET');
    $router->addRoute('/admin/users/store', [AdminUsersController::class, 'store'], 'POST');
    $router->addRoute('/admin/users/edit/([0-9]+)', [AdminUsersController::class, 'edit'], 'GET');
    $router->addRoute('/admin/users/destroy/([0-9]+)', [AdminUsersController::class, 'destroy'], 'POST');

    // 記事管理のための公開用CRUDルート
    $router->addRoute('/articles', [ArticlesController::class, 'index'], 'GET');
    $router->addRoute('/articles/show/([0-9]+)', [ArticlesController::class, 'show'], 'GET');

    // 記事管理のための管理者用CRUDルート
    $router->addRoute('/admin/articles', [AdminArticlesController::class, 'index'], 'GET');
    $router->addRoute('/admin/articles/create', [AdminArticlesController::class, 'create'], 'GET');
    $router->addRoute('/admin/articles/store', [AdminArticlesController::class, 'store'], 'POST');
    $router->addRoute('/admin/articles/edit/([0-9]+)', [AdminArticlesController::class, 'edit'], 'GET');
    $router->addRoute('/admin/articles/update/([0-9]+)', [AdminArticlesController::class, 'update'], 'POST');
    $router->addRoute('/admin/articles/destroy/([0-9]+)', [AdminArticlesController::class, 'destroy'], 'POST');
    $router->addRoute('/admin/articles/show/([0-9]+)', [AdminArticlesController::class, 'show'], 'GET');

    // アクセスログ表示用のルート
    $router->addRoute('/admin/logs', [AdminController::class, 'accessLogs'], 'GET');
}
