<?php
// ファイル: /app/Controllers/AdminController.php

namespace App\Controllers;

use App\Models\User;
use App\Models\AccessLog;

class AdminController extends Controller
{
    /**
     * 管理者ログインフォームの表示
     */
    public function loginForm()
    {
        // 既にログイン済みで、管理者権限を持つ場合はダッシュボードへリダイレクト
        if (isset($_SESSION['user_id']) && isset($_SESSION['user_role']) && $_SESSION['user_role'] === 'admin') {
            header('Location: /admin/dashboard');
            exit;
        }

        // ログインフォームを表示するためのデータを準備
        $data = [
            'title' => '管理者ログイン',
            'page_heading' => '管理者ログイン',
            'page_message' => '管理者アカウントでログインしてください。',
            'errors' => $_SESSION['errors'] ?? [],
            'old_identifier' => $_SESSION['old_identifier'] ?? ''
        ];
        
        // セッションから一時的なエラーメッセージと入力値を削除
        unset($_SESSION['errors']);
        unset($_SESSION['old_identifier']);

        $this->render('admin/login', $data);
    }

    /**
     * 管理者ログイン処理
     */
    public function authenticate()
    {
        $identifier = trim(filter_input(INPUT_POST, 'identifier', FILTER_UNSAFE_RAW));
        $password = filter_input(INPUT_POST, 'password', FILTER_UNSAFE_RAW);

        $errors = [];
        $old_identifier = $identifier;

        // 入力値のバリデーション
        if (empty($identifier) || empty($password)) {
            $errors[] = 'ユーザー名/メールアドレスとパスワードを入力してください。';
        }

        if (!empty($errors)) {
            $_SESSION['errors'] = $errors;
            $_SESSION['old_identifier'] = $old_identifier;
            header('Location: /admin');
            exit;
        }

        try {
            // ユーザーを検索
            $user = User::findUserByIdentifier($identifier);

            // ユーザーが見つかり、パスワードが一致し、かつ管理者権限を持つか確認
            if ($user && User::verifyPassword($password, $user['password']) && $user['role'] === 'admin') {
                // ログイン成功
                $_SESSION['user_id'] = $user['id'];
                $_SESSION['username'] = $user['username'];
                $_SESSION['user_role'] = 'admin';

                header('Location: /admin/dashboard');
                exit;
            } else {
                // ログイン失敗（認証情報が不正、または管理者ではない場合）
                $_SESSION['errors'] = ['ユーザー名またはパスワードが正しくありません。'];
                $_SESSION['old_identifier'] = $old_identifier;
                header('Location: /admin');
                exit;
            }
        } catch (\Exception $e) {
            // 予期せぬエラー
            error_log("Error during admin login: " . $e->getMessage());
            $_SESSION['errors'] = ['システムエラーが発生しました。もう一度お試しください。'];
            $_SESSION['old_identifier'] = $old_identifier;
            header('Location: /admin');
            exit;
        }
    }

    /**
     * 管理者ダッシュボードの表示
     */
    public function dashboard()
    {
        // ログインしていない、または管理者ではない場合はリダイレクト
        if (!isset($_SESSION['user_id']) || $_SESSION['user_role'] !== 'admin') {
            header('Location: /admin');
            exit;
        }

        $data = [
            'title' => '管理者ダッシュボード',
            'page_heading' => '管理者ダッシュボード',
            'page_message' => 'ようこそ、管理者 ' . htmlspecialchars($_SESSION['username']) . '様'
        ];

        $this->render('admin/dashboard', $data);
    }

    /**
     * ルーティング設定に合わせて、dashboardメソッドを呼び出すインデックスメソッド
     */
    public function index()
    {
        $this->dashboard();
    }

    /**
     * アクセスログ一覧ページの表示（ページング対応）
     */
    public function accessLogs()
    {
        // 1ページあたりのアイテム数を設定
        $perPage = 10;
        
        // 現在のページ番号を取得
        // GETパラメータ 'page' が存在しない場合は 1 を使用
        $currentPage = $_GET['page'] ?? 1;

        // モデルのgetPaginatedLogsメソッドを呼び出して、ページングされたデータを取得
        // ここで、モデルがページングロジック全体を処理します。
        $paginatedData = AccessLog::getPaginatedLogs($perPage, $currentPage);

        // ビューに渡すデータ配列を作成
        $data = [
            'title' => 'アクセスログ',
            'page_heading' => 'アクセスログ一覧',
            'page_message' => 'サイトへのアクセス履歴です。',
            'logs' => $paginatedData['logs'] ?? [], // nullの場合に備えて空の配列を設定
            'pager' => $paginatedData['pager'] ?? ['links' => ''], // nullの場合に備えて空の配列を設定
        ];
        
        // ビューをレンダリング
        $this->render('admin/access_logs', $data);
    }
}
