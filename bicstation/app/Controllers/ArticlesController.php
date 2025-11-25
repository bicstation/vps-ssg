<?php
// public_html/admin/app/Controllers/ArticlesController.php

namespace App\Controllers;

use App\Controllers\Controller;
use App\Models\Articles;

/**
 * 管理者用記事管理コントローラ
 */
class ArticlesController extends Controller
{
    /**
     * 記事一覧を表示する
     */
    public function index()
    {
        $articles = Articles::getAll();
        $this->render('articles/index', ['articles' => $articles]);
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
        $this->render('articles/show', ['article' => $article]);
    }

    /**
     * 新規記事作成フォームを表示する
     */
    public function create()
    {
        $this->render('articles/create');
    }

    /**
     * 新しい記事を保存する
     */
    public function store()
    {
        if ($_SERVER['REQUEST_METHOD'] === 'POST') {
            // ここでユーザー認証を行い、ユーザーIDを取得する
            // ユーザーIDはセッション等から取得するのが一般的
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
        $this->render('articles/edit', ['article' => $article]);
    }

    /**
     * 記事を更新する
     * @param int $id 記事ID
     */
    public function update(int $id)
    {
        if ($_SERVER['REQUEST_METHOD'] === 'POST') {
            Articles::update($id, $_POST);
            header('Location: /admin/articles/show/' . $id);
            exit;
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