<?php
// public_html/app/Controllers/UsersController.php

namespace App\Controllers;


// 以下の行を追加
use App\Models\User;

class UsersController extends Controller
{
    // ... 他のメソッド（login, register, logout など） ...

    /**
     * マイページを表示する
     */
    public function mypage()
    {
        // ログイン済みかチェック
        if (!isset($_SESSION['user_id'])) {
            // ログインしていなければログインページにリダイレクト
            header('Location: /login');
            exit;
        }

        // ビューに渡すデータ
        $data = [
            'title' => 'マイページ',
            'user' => [
                'name' => $_SESSION['username'] ?? 'ゲスト',
                'email' => $_SESSION['email'] ?? '情報なし',
                'role' => $_SESSION['user_role'] ?? '一般ユーザー'
            ]
        ];

        // 'mypage/index' ビューをレンダリング
        $this->render('mypage/index', $data);
    }

        /**
     * プロフィール編集ページを表示する
     */
    public function profile()
    {
        // ログイン済みかチェック
        if (!isset($_SESSION['user_id'])) {
            header('Location: /login');
            exit;
        }

        $userModel = new User();
        $user = $userModel->findById($_SESSION['user_id']);

        if (!$user) {
            // ユーザーが見つからない場合はログアウトしてリダイレクト
            header('Location: /logout');
            exit;
        }

        $data = [
            'title' => 'プロフィール編集',
            'user' => $user
        ];

        $this->render('mypage/profile/index', $data);
    }

    /**
     * プロフィール情報を更新する
     */
    public function updateProfile()
    {
        // ログイン済みかチェック
        if (!isset($_SESSION['user_id'])) {
            header('Location: /login');
            exit;
        }

        // POSTデータからユーザー名とメールアドレスを取得
        $username = $_POST['username'] ?? '';
        $email = $_POST['email'] ?? '';
        $newPassword = $_POST['new_password'] ?? '';
        $userId = $_SESSION['user_id'];

        // バリデーション
        $errors = [];
        if (empty($username)) {
            $errors['username'] = 'ユーザー名は必須です。';
        }
        if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
            $errors['email'] = '有効なメールアドレスを入力してください。';
        }

        // パスワードが入力された場合、バリデーションを行う
        if (!empty($newPassword) && strlen($newPassword) < 8) {
            $errors['password'] = 'パスワードは8文字以上で入力してください。';
        }

        // バリデーションエラーがあれば、セッションに保存してリダイレクト
        if (!empty($errors)) {
            $_SESSION['errors'] = $errors;
            header('Location: /profile');
            exit;
        }

        $userModel = new User();
        $userData = [
            'username' => $username,
            'email' => $email
        ];

        // パスワードが入力されていればハッシュ化して追加
        if (!empty($newPassword)) {
            $userData['password'] = password_hash($newPassword, PASSWORD_DEFAULT);
        }

        // データベースを更新
        $userModel->update($userId, $userData);

        // 成功メッセージをセッションに保存
        $_SESSION['success_message'] = 'プロフィール情報が更新されました。';
        
        // セッション内のユーザー名も更新
        $_SESSION['username'] = $username;
        $_SESSION['email'] = $email;

        // プロフィールページにリダイレクト
        header('Location: /profile');
        exit;
    }
}