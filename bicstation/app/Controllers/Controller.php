<?php
namespace App\Controllers;

use Core\View;
use App\Services\AuthService;

/**
 * すべてのコントローラーの基底クラス
 */
class Controller
{
    /**
     * @var AuthService 認証サービスのインスタンス
     */
    protected $authService;

    /**
     * コンストラクタ
     */
    public function __construct()
    {
        // AuthServiceインスタンスを正しく初期化
        // 以前のエラーメッセージから、この初期化が失敗しているか、
        // そもそも呼び出されていない可能性があります。
        // ここで確実にインスタンスを作成します。
        $this->authService = new AuthService();
    }

    /**
     * ビューをレンダリングする
     * @param string $viewName レンダリングするビューファイル名 (例: 'home/index')
     * @param array $data ビューに渡すデータ
     * @param string $layoutName 使用するレイアウトファイル名
     */
    protected function render($viewName, $data = [], $layoutName = 'default')
    {
        // Viewクラスのインスタンスを作成
        $view = new View($viewName, $layoutName);

        // ログイン状態と管理者状態をビューに渡す
        $data['isLoggedIn'] = $this->authService->isLoggedIn();
        $data['isAdmin'] = $this->authService->isAdmin();

        // データをViewインスタンスに割り当てる
        foreach ($data as $key => $value) {
            $view->assign($key, $value);
        }

        // Viewクラスにレンダリングを任せる
        $view->render();
    }

    /**
     * ユーザーがログインしていることを確認し、そうでない場合はログインページにリダイレクトする
     */
    protected function requireLogin()
    {
        if (!$this->authService->isLoggedIn()) {
            header('Location: /login');
            exit;
        }
    }

    /**
     * ユーザーが管理者であることを確認し、そうでない場合はログインページにリダイレクトする
     */
    protected function requireAdmin()
    {
        if (!$this->authService->isAdmin()) {
            header('Location: /login');
            exit;
        }
    }
}

