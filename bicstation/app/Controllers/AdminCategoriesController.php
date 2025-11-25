<?php
// app/Controllers/AdminCategoriesController.php

namespace App\Controllers;

use App\Controllers\Controller; // ControllersディレクトリのControllerを使用
use App\Models\Category;
use App\Helpers\SlugHelper;

/**
 * 管理者用カテゴリ管理コントローラ
 */
class AdminCategoriesController extends Controller
{
    /**
     * @var Category カテゴリモデルのインスタンス
     */
    protected $category;

    public function __construct()
    {
        // 親クラス（Controller）のコンストラクタを明示的に呼び出す
        // これにより、親クラスで定義されているAuthServiceが初期化される
        parent::__construct();

        // ここで管理者の権限を確認
        $this->requireAdmin();

        // Categoryモデルのインスタンスを作成
        $this->category = new Category();
    }

    /**
     * カテゴリ一覧を表示する
     */
    public function index()
    {
        $categories = $this->category->all();
        // view()からrender()に変更
        $this->render('admin/categories/index', ['categories' => $categories]);
    }

    /**
     * 新しいカテゴリを作成する
     */
    public function store()
    {
        if ($_SERVER['REQUEST_METHOD'] === 'POST') {
            $name = trim($_POST['name']);
            // parent_id がない場合はnull、ある場合は整数に変換
            $parentId = empty($_POST['parent_id']) ? null : (int)$_POST['parent_id'];

            if (!empty($name)) {
                // Here we replace the slug generation logic with the helper function call
                $slug = SlugHelper::generateUniqueSlug($name);

                $this->category->create([
                    'name' => $name,
                    'slug' => $slug, // slugをcreateメソッドに渡す
                    'parent_id' => $parentId
                ]);

                header('Location: /admin/categories');
                exit;
            }
        }
    }


    /**
     * カテゴリを更新する
     *
     * @param int $id
     */
    public function update($id)
    {
        if ($_SERVER['REQUEST_METHOD'] === 'POST') {
            $name = trim($_POST['name']);
            // parent_id がない場合はnull、ある場合は整数に変換
            $parentId = empty($_POST['parent_id']) ? null : (int)$_POST['parent_id'];

            if (!empty($name)) {
                $this->category->update($id, ['name' => $name, 'parent_id' => $parentId]);
                header('Location: /admin/categories');
                exit;
            }
        }
    }

    /**
     * カテゴリを削除する
     *
     * @param int $id
     */
    public function destroy($id)
    {
        if ($_SERVER['REQUEST_METHOD'] === 'POST') {
            $this->category->delete($id);
            header('Location: /admin/categories');
            exit;
        }
    }
}
