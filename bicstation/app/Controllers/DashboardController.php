<?php
// app/Controllers/DashboardController.php

namespace App\Controllers;

// 基底コントローラーを継承
class DashboardController extends Controller
{
    public function index()
    {
        error_log("Debug (DashboardController::index): Accessing dashboard."); // Debug: Entered method

        // ログインチェック
        if (!isset($_SESSION['user_id'])) {
            // 未ログインの場合はログインページへリダイレクト
            $_SESSION['errors'] = ['ダッシュボードにアクセスするにはログインが必要です。'];
            // ★★★ 追加/変更 ★★★
            error_log("Debug (DashboardController::index): NOT logged in. Redirecting to /login. Session: " . print_r($_SESSION, true));
            // ★★★ ここまで ★★★
            header('Location: /login');
            exit;
        }

        // 一般ユーザーのダッシュボードなので、admin権限がある場合は管理者ダッシュボードへリダイレクト
        if (isset($_SESSION['user_role']) && $_SESSION['user_role'] === 'admin') {
            // ★★★ 追加/変更 ★★★
            error_log("Debug (DashboardController::index): Logged in as ADMIN. Redirecting from user dashboard to /admin/dashboard. Session: " . print_r($_SESSION, true));
            // ★★★ ここまで ★★★
            header('Location: /admin/dashboard');
            exit;
        }

        // ★★★ 追加/変更 ★★★
        error_log("Debug (DashboardController::index): Logged in as USER. Displaying user dashboard. Session: " . print_r($_SESSION, true));
        // ★★★ ここまで ★★★

        $data = [
            'title' => 'ユーザーダッシュボード - ビックステーションPCアフィリエイト',
            'page_heading' => 'ユーザーダッシュボード',
            'page_message' => 'ログイン中のユーザー専用ページです。'
        ];
        $this->render('dashboard/index', $data);
    }
}