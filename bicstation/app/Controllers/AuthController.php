<?php
// ファイル: /app/Controllers/AuthController.php

namespace App\Controllers;

use App\Models\User; // Userモデルをuseでインポート

class AuthController extends Controller
{
    /**
     * ユーザー登録フォームの表示
     */
    public function register()
    {
        error_log("Debug (AuthController::register): Displaying registration form."); // Added debug log
        $data = [
            'title' => 'ユーザー登録',
            'page_heading' => '新規ユーザー登録',
            'page_message' => 'アカウントを作成して、サービスを利用しましょう。',
            'errors' => $_SESSION['errors'] ?? [], // エラーメッセージがあれば取得
            'old_input' => $_SESSION['old_input'] ?? [] // 入力値があれば取得
        ];
        // セッションから一時的なエラーメッセージと入力値を削除
        unset($_SESSION['errors']);
        unset($_SESSION['old_input']);

        $this->render('auth/register', $data);
    }

    /**
     * ユーザー登録処理
     */
    public function registerPost()
    {
        error_log("Debug (AuthController::registerPost): Processing registration."); // Added debug log
        // FILTER_SANITIZE_STRING を修正
        $username = trim(filter_input(INPUT_POST, 'username', FILTER_UNSAFE_RAW));
        $email = filter_input(INPUT_POST, 'email', FILTER_SANITIZE_EMAIL);
        $password = filter_input(INPUT_POST, 'password', FILTER_UNSAFE_RAW); // 生パスワード
        $confirmPassword = filter_input(INPUT_POST, 'confirm_password', FILTER_UNSAFE_RAW);

        $errors = [];
        $old_input = ['username' => $username, 'email' => $email];

        // バリデーション
        if (empty($username)) {
            $errors[] = 'ユーザー名は必須です。';
        } elseif (mb_strlen($username) < 3 || mb_strlen($username) > 20) {
            $errors[] = 'ユーザー名は3文字以上20文字以内で入力してください。';
        }

        if (empty($email)) {
            $errors[] = 'メールアドレスは必須です。';
        } elseif (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
            $errors[] = '有効なメールアドレスを入力してください。';
        } else {
            // メールアドレスの重複チェック
            if (User::findUserByIdentifier($email)) {
                $errors[] = 'このメールアドレスは既に登録されています。';
            }
        }

        if (empty($password)) {
            $errors[] = 'パスワードは必須です。';
        } elseif (mb_strlen($password) < 6) {
            $errors[] = 'パスワードは6文字以上で入力してください。';
        } elseif ($password !== $confirmPassword) {
            $errors[] = 'パスワードと確認用パスワードが一致しません。';
        }

        if (!empty($errors)) {
            $_SESSION['errors'] = $errors;
            $_SESSION['old_input'] = $old_input;
            error_log("Debug (AuthController::registerPost): Validation errors. Redirecting to /register. Errors: " . implode(', ', $errors)); // Added debug log
            header('Location: /register'); // エラーがあればフォームに戻す
            exit;
        }

        // ユーザー登録処理
        try {
            // ユーザー名をユニークにするために、メールアドレスとは別に重複チェック
            // ここでUser::findUserByIdentifierを使っている場合、Userモデルでの重複チェックも重要です
            if (User::findUserByUsername($username)) { // ユーザー名での重複チェックは別途メソッドを用意するのが良い
                 $_SESSION['errors'] = ['このユーザー名は既に使われています。'];
                 $_SESSION['old_input'] = $old_input;
                 error_log("Debug (AuthController::registerPost): Username already exists. Redirecting to /register. Username: " . $username); // Added debug log
                 header('Location: /register');
                 exit;
            }

            User::createUser($username, $email, $password, 'user'); // デフォルトで一般ユーザーとして登録
            $_SESSION['success_message'] = 'ユーザー登録が完了しました。ログインしてください。';
            error_log("Debug (AuthController::registerPost): User registered successfully. Redirecting to /login."); // Added debug log
            header('Location: /login'); // 登録成功後、ログインページへリダイレクト
            exit;
        } catch (\Exception $e) {
            error_log("User Registration Error: " . $e->getMessage());
            $_SESSION['errors'] = ['ユーザー登録中にエラーが発生しました。もう一度お試しください。'];
            $_SESSION['old_input'] = $old_input;
            error_log("Debug (AuthController::registerPost): Exception during registration. Redirecting to /register. Error: " . $e->getMessage()); // Added debug log
            header('Location: /register');
            exit;
        }
    }

    /**
     * ログインフォームの表示
     */
    public function login()
    {
        // 既にログイン済みの場合は、ユーザーの役割に応じて適切なダッシュボードへリダイレクト
        if (isset($_SESSION['user_id'])) {
            if (isset($_SESSION['user_role']) && $_SESSION['user_role'] === 'admin') {
                error_log("Debug (AuthController::login): Logged in as ADMIN. Redirecting to /admin/dashboard. Session: " . print_r($_SESSION, true)); // Added debug log
                header('Location: /admin/dashboard'); // 管理者なら管理者ダッシュボードへ
                exit;
            } else {
                error_log("Debug (AuthController::login): Logged in as USER. Redirecting to /dashboard. Session: " . print_r($_SESSION, true)); // Added debug log
                header('Location: /dashboard'); // それ以外（一般ユーザー）なら一般ユーザーダッシュボードへ
                exit;
            }
        }

        error_log("Debug (AuthController::login): NOT logged in. Displaying login form. Session: " . print_r($_SESSION, true)); // Added debug log

        $data = [
            'title' => 'ログイン',
            'page_heading' => 'ログイン',
            'page_message' => '登録済みのアカウントでログインしてください。',
            'errors' => $_SESSION['errors'] ?? [],
            'success_message' => $_SESSION['success_message'] ?? null, // ★null に変更
            'old_identifier' => $_SESSION['old_identifier'] ?? ''
        ];
        unset($_SESSION['errors']);
        unset($_SESSION['success_message']); // ★null に合わせた場合は空配列から変更
        unset($_SESSION['old_identifier']);

        $this->render('auth/login', $data);
    }

    /**
     * ログイン処理
     */
    public function loginPost()
    {
        error_log("Debug (AuthController::loginPost): Processing login request."); // Added debug log
        // FILTER_SANITIZE_STRING を修正
        $identifier = trim(filter_input(INPUT_POST, 'identifier', FILTER_UNSAFE_RAW));
        $password = filter_input(INPUT_POST, 'password', FILTER_UNSAFE_RAW); // 生パスワード

        $errors = [];
        $old_identifier = $identifier;

        if (empty($identifier) || empty($password)) {
            $errors[] = 'ユーザー名/メールアドレスとパスワードを入力してください。';
        }

        if (!empty($errors)) {
            $_SESSION['errors'] = $errors;
            $_SESSION['old_identifier'] = $old_identifier;
            error_log("Debug (AuthController::loginPost): Validation errors. Redirecting to /login. Errors: " . implode(', ', $errors)); // Added debug log
            header('Location: /login');
            exit;
        }

        // ここからデータベースクエリ関連のデバッグを追加
        try {
            $user = User::findUserByIdentifier($identifier);

            if ($user && User::verifyPassword($password, $user['password'])) {
                // ログイン成功
                $_SESSION['user_id'] = $user['id'];
                $_SESSION['username'] = $user['username'];
                $_SESSION['user_role'] = $user['role']; // ユーザーの役割をセッションに保存

                // ログイン後のリダイレクト先を権限によって分岐
                if ($user['role'] === 'admin') {
                    error_log("Debug (AuthController::loginPost): Login successful as ADMIN. Redirecting to /admin/dashboard. Session: " . print_r($_SESSION, true)); // Added debug log
                    header('Location: /admin/dashboard'); // 管理者ダッシュボードへ
                } else {
                    error_log("Debug (AuthController::loginPost): Login successful as USER. Redirecting to /dashboard. Session: " . print_r($_SESSION, true)); // Added debug log
                    header('Location: /dashboard'); // 一般ユーザーダッシュボードへ
                }
                exit;
            } else {
                // ログイン失敗
                $_SESSION['errors'] = ['ユーザー名またはパスワードが正しくありません。'];
                $_SESSION['old_identifier'] = $old_identifier;
                error_log("Debug (AuthController::loginPost): Login failed (invalid credentials). Redirecting to /login. Session: " . print_r($_SESSION, true)); // Added debug log
                header('Location: /login');
                exit;
            }
        } catch (\PDOException $e) {
            // データベースエラーが発生した場合の処理
            error_log("Error (AuthController::loginPost): Database query failed. " . $e->getMessage()); // DBエラーを詳細にログ
            $_SESSION['errors'] = ['データベースエラーが発生しました。しばらくしてから再度お試しください。'];
            $_SESSION['old_identifier'] = $old_identifier;
            header('Location: /login');
            exit;
        } catch (\Exception $e) {
            // その他の予期せぬエラー
            error_log("Error (AuthController::loginPost): Unexpected error during login. " . $e->getMessage());
            $_SESSION['errors'] = ['システムエラーが発生しました。しばらくしてから再度お試しください。'];
            $_SESSION['old_identifier'] = $old_identifier;
            header('Location: /login');
            exit;
        }
    }

    /**
     * ログアウト処理
     */
    public function logout()
    {
        error_log("Debug (AuthController::logout): Processing logout."); // Added debug log
        // セッションの破棄
        $_SESSION = []; // セッション変数を全てクリア
        if (ini_get("session.use_cookies")) {
            $params = session_get_cookie_params();
            setcookie(session_name(), '', time() - 42000,
                $params["path"], $params["domain"],
                $params["secure"], $params["httponly"]
            );
        }
        session_destroy();

        $_SESSION['success_message'] = 'ログアウトしました。'; // ログアウトメッセージ
        error_log("Debug (AuthController::logout): Logged out successfully. Redirecting to /."); // Added debug log
        header('Location: /'); // トップページへリダイレクト
        exit;
    }
}