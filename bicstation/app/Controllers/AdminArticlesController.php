<?php

// public_html/app/Controllers/AdminArticlesController.php

namespace App\Controllers;

use App\Core\Response;
use App\Controllers\Controller;
use App\Models\Articles;
use App\Models\CategoryModel; // CategoryModel をインポート

/**
 * 管理者用記事管理コントローラ
 */
class AdminArticlesController extends Controller
{
    /**
     * コンストラクタで管理者権限をチェック
     */
    public function __construct()
    {
        // 常にController基底クラスのコンストラクタを呼び出す
        parent::__construct();

        // このコントローラのアクションは全て管理者専用
        $this->requireAdmin();
    }

    /**
     * 記事一覧を表示する
     */
    public function index()
    {
        $articles = Articles::getAll();
        $this->render('admin/articles/index', ['articles' => $articles]);
    }

    /**
     * 記事詳細を表示する
     * @param int $id 記事ID
     */
    public function show(int $id)
    {
        $article = Articles::getById($id);
        if (!$article) {
            header("HTTP/1.0 404 Not Found");
            echo "記事が見つかりません。";
            return;
        }
        $this->render('admin/articles/show', ['article' => $article]);
    }

    /**
     * 新規記事作成フォームを表示する
     */
    public function create()
    {
        // CategoryModelをインスタンス化
        $categoryModel = new CategoryModel();
        // タイプが'article'のカテゴリのみを取得
        $categories = $categoryModel->getCategoriesByType('article');

        // カテゴリデータをビューに渡す
        $this->render('admin/articles/create', ['categories' => $categories]);
    }

    /**
     * 新しい記事を保存する
     */
    public function store()
    {
        if ($_SERVER['REQUEST_METHOD'] === 'POST') {
            // ここでユーザーIDを取得する
            // $userId = $_SESSION['user_id'];
            $_POST['user_id'] = 1; // デモ用に固定
            Articles::create($_POST);
            header('Location: /admin/articles');
            exit;
        }
    }

    /**
     * 記事編集フォームを表示する
     * @param int $id 記事ID
     */
    public function edit(int $id)
    {
        $article = Articles::getById($id);
        if (!$article) {
            header("HTTP/1.0 404 Not Found");
            echo "記事が見つかりません。";
            return;
        }

        // CategoryModel をインスタンス化
        $categoryModel = new CategoryModel();
        // タイプが'article'のカテゴリのみを取得
        $categories = $categoryModel->getCategoriesByType('article');

        // var_dump($categories); // デバッグ用

        // 記事データとカテゴリデータを両方ビューに渡す
        $this->render('admin/articles/edit', ['article' => $article, 'categories' => $categories]);
    }

    /**
     * 記事を更新する
     * @param int $id 記事ID
     */
    // Ajax通信を考慮した修正案
    public function update(int $id)
    {
        if ($_SERVER['REQUEST_METHOD'] === 'POST') {
            try {
                Articles::update($id, $_POST);
                // 成功した場合、JSON形式で成功メッセージを返す
                Response::json(['status' => 'success', 'message' => '記事が正常に更新されました。']);
            } catch (\Exception $e) {
                // 失敗した場合、JSON形式でエラーメッセージを返す
                Response::json(['status' => 'error', 'message' => '記事の更新に失敗しました。'], 500);
            }
        }
    }

    /**
     * 記事を削除する
     * @param int $id 記事ID
     */
    public function destroy(int $id)
    {
        if ($_SERVER['REQUEST_METHOD'] === 'POST') {
            Articles::delete($id);
            header('Location: /admin/articles');
            exit;
        }
    }
}
