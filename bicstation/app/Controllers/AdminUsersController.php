<?php
// app/Controllers/AdminUsersController.php
namespace App\Controllers;

use App\Core\View;
use App\Controllers\Controller;
use App\Models\User;

class AdminUsersController extends Controller
{
    /**
     * ユーザー一覧を表示する
     */
    public function index()
    {
        // Userモデルを使用してすべてのユーザーデータを取得
        $users = User::getAll();
        
        // ユーザーリストをビューに渡してレンダリング
        return $this->render('admin/users/index', ['users' => $users]);
    }

    /**
     * 新規ユーザー作成フォームを表示する
     */
    public function create()
    {
        // 作成フォーム用のビューをレンダリング
        return $this->render('admin/users/form', ['user' => null]);
    }

    /**
     * ユーザーデータを保存する（新規作成・更新）
     */
    public function store()
    {
        // POSTデータを取得
        $data = $_POST;
        
        // IDがある場合は更新、ない場合は新規作成
        if (isset($data['id']) && $data['id'] > 0) {
            // 更新処理
            $user = new User();
            $user->update($data['id'], $data);
        } else {
            // 新規作成処理
            $user = new User();
            $user->create($data);
        }

        // ユーザー一覧ページへリダイレクト
        header('Location: /admin/users');
        exit;
    }

    /**
     * ユーザー編集フォームを表示する
     */
    public function edit($id)
    {
        // 指定されたIDのユーザーデータを取得
        $user = User::findById($id);

        // ユーザーデータが見つからない場合は404エラー
        if (!$user) {
            // 例: 404ページにリダイレクト
            header('Location: /404');
            exit;
        }

        // ユーザーデータをビューに渡してレンダリング
        return $this->render('admin/users/form', ['user' => $user]);
    }

    /**
     * ユーザーを削除する
     */
    public function destroy($id)
    {
        // 指定されたIDのユーザーを削除
        User::delete($id);
        
        // ユーザー一覧ページへリダイレクト
        header('Location: /admin/users');
        exit;
    }
}
