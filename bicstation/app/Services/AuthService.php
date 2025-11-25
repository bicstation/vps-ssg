<?php
// public_html/app/Services/AuthService.php

namespace App\Services;

use App\Models\User;

/**
 * 認証サービス
 * ユーザーのログイン状態と権限を管理します
 */
class AuthService
{
    /**
     * @var User ユーザーモデルのインスタンス
     */
    protected $userModel;

    /**
     * コンストラクタ
     */
    public function __construct()
    {
        $this->userModel = new User();
        // セッションが開始されていない場合は開始する
        if (session_status() == PHP_SESSION_NONE) {
            session_start();
        }
    }

    /**
     * ユーザーをログインさせる
     * @param string $email
     * @param string $password
     * @return bool
     */
    public function login(string $email, string $password): bool
    {
        $user = $this->userModel->getUserByEmail($email);

        if ($user && password_verify($password, $user['password'])) {
            // ログイン成功
            $_SESSION['user_id'] = $user['id'];
            $_SESSION['user_role'] = $user['role'];
            return true;
        }

        return false;
    }

    /**
     * ユーザーをログアウトさせる
     */
    public function logout()
    {
        session_unset();
        session_destroy();
    }

    /**
     * ユーザーがログインしているか確認する
     * @return bool
     */
    public function isLoggedIn(): bool
    {
        return isset($_SESSION['user_id']);
    }

    /**
     * ユーザーが管理者権限を持っているか確認する
     * @return bool
     */
    public function isAdmin(): bool
    {
        return isset($_SESSION['user_role']) && $_SESSION['user_role'] === 'admin';
    }

    /**
     * ログイン中のユーザーのIDを取得する
     * @return int|null
     */
    public function getCurrentUserId(): ?int
    {
        return $_SESSION['user_id'] ?? null;
    }
    /**
     * メールアドレスでユーザーを取得する
     * @param string $email
     * @return array|null ユーザーデータ、見つからない場合はnull
     */
    public static function findByEmail(string $email): ?array
    {
        $sql = "SELECT * FROM " . self::$table . " WHERE email = :email LIMIT 1";
        $params = [':email' => $email];
        $result = self::query($sql, $params);
        return $result[0] ?? null;
    }
}
