<?php
// public_html/app/Controllers/CommentsController.php

namespace App\Controllers;

use App\Models\Comment;

class CommentsController extends Controller
{
    /**
     * 新しいコメントを保存する
     */
    public function store()
    {
        // ログイン済みかチェック
        if (!isset($_SESSION['user_id'])) {
            header('Location: /login');
            exit;
        }

        // POSTデータから情報を取得
        $commentableId = $_POST['commentable_id'] ?? null;
        $commentableType = $_POST['commentable_type'] ?? null;
        $userId = $_SESSION['user_id'];
        $commentText = $_POST['comment_text'] ?? '';

        // バリデーション
        $errors = [];
        if (empty(trim($commentText))) {
            $errors['comment_text'] = 'コメントを入力してください。';
        }

        // データの準備
        $data = [
            'commentable_id' => $commentableId,
            'commentable_type' => $commentableType,
            'user_id' => $userId,
            'comment_text' => $commentText,
            'created_at' => date('Y-m-d H:i:s')
        ];

        // バリデーションエラーがあれば、セッションに保存してリダイレクト
        if (!empty($errors)) {
            $_SESSION['errors'] = $errors;
            // リダイレクト先のパスを動的に生成
            $redirectPath = '/' . strtolower($commentableType) . '/show/' . $commentableId;
            header('Location: ' . $redirectPath);
            exit;
        }

        // データベースに保存
        Comment::create($data);

        // 成功メッセージをセッションに保存
        $_SESSION['success_message'] = 'コメントが投稿されました。';

        // 元のページにリダイレクト
        $redirectPath = '/' . strtolower($commentableType) . '/show/' . $commentableId;
        header('Location: ' . $redirectPath);
        exit;
    }
}