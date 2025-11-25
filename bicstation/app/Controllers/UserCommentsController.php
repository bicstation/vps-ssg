<?php
// public_html/app/Controllers/UserCommentsController.php

namespace App\Controllers;

use App\Models\Comment;

class UserCommentsController extends Controller
{
    /**
     * ログイン中のユーザーのコメント一覧を表示する
     */
    public function index()
    {
        // ログイン済みかチェックし、未ログインならログインページにリダイレクト
        if (!isset($_SESSION['user_id'])) {
            header('Location: /login');
            exit;
        }

        $userId = $_SESSION['user_id'];
        
        // ユーザーのコメントをすべて取得
        $comments = Comment::findByUserId($userId);

        // ビューにデータを渡して表示
        $this->render('mypage/comments/index', ['comments' => $comments]);
        // $this->render('mypage/index', $data);
    }
    

    /**
     * コメント編集フォームを表示する
     *
     * @param int $id
     */
    public function edit(int $id)
    {
        // ログイン済みかチェック
        if (!isset($_SESSION['user_id'])) {
            header('Location: /login');
            exit;
        }

        $userId = $_SESSION['user_id'];
        
        // コメントを取得し、そのコメントがログインユーザーのものであるか確認
        $comment = Comment::find($id);

        if (!$comment || $comment['user_id'] != $userId) {
            // 該当コメントが存在しない、またはユーザーのコメントでない場合は不正アクセスとして処理
            // エラーメッセージをセッションに保存してリダイレクト
            $_SESSION['error_message'] = '不正なアクセスです。';
            header('Location: /mypage/comments');
            exit;
        }

        // ビューにデータを渡して表示
        $this->render('mypage/comments/edit', ['comment' => $comment]);
    }

    /**
     * コメントを更新する
     *
     * @param int $id
     */
    public function update(int $id)
    {
        // ログイン済みかチェック
        if (!isset($_SESSION['user_id'])) {
            header('Location: /login');
            exit;
        }

        $userId = $_SESSION['user_id'];

        // コメントを取得し、所有者か確認
        $comment = Comment::find($id);

        if (!$comment || $comment['user_id'] != $userId) {
            // 権限がない場合は不正アクセスとして処理
            $_SESSION['error_message'] = '不正なアクセスです。';
            header('Location: /mypage/comments');
            exit;
        }
        
        $commentText = $_POST['comment_text'] ?? '';

        // バリデーション
        if (empty(trim($commentText))) {
            $_SESSION['errors']['comment_text'] = 'コメントを入力してください。';
            header('Location: /mypage/comments/edit/' . $id);
            exit;
        }

        // データベースを更新
        Comment::update($id, ['comment_text' => $commentText]);
        $_SESSION['success_message'] = 'コメントが更新されました。';

        header('Location: /mypage/comments');
        exit;
    }

    /**
     * コメントを削除する
     *
     * @param int $id
     */
    public function destroy(int $id)
    {
        // ログイン済みかチェック
        if (!isset($_SESSION['user_id'])) {
            header('Location: /login');
            exit;
        }

        $userId = $_SESSION['user_id'];

        // コメントを取得し、所有者か確認
        $comment = Comment::find($id);

        if (!$comment || $comment['user_id'] != $userId) {
            // 権限がない場合は不正アクセスとして処理
            $_SESSION['error_message'] = '不正なアクセスです。';
            header('Location: /mypage/comments');
            exit;
        }

        // データベースから削除
        Comment::delete($id);
        $_SESSION['success_message'] = 'コメントが削除されました。';

        header('Location: /mypage/comments');
        exit;
    }
}