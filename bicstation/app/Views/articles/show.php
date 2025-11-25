<?php
// public_html/app/Views/articles/show.php
use App\Models\Comment;

// コメント対象のIDとタイプを取得
$commentableId = $article['id'] ?? null;
$commentableType = 'articles'; // このページは記事なので 'articles' を指定

// 記事IDが存在する場合のみコメントを取得
if ($commentableId) {
    $comments = Comment::findByCommentable($commentableId, $commentableType);
} else {
    // 記事IDがない場合は空の配列を設定
    $comments = [];
}

// ユーザーがログインしているか確認
$isLoggedIn = isset($_SESSION['user_id']);
?>
<div class="bg-white shadow-lg rounded-lg p-6 max-w-4xl w-full my-4">
    <div class="flex items-center justify-between mb-6">
        <h1 class="text-3xl font-bold text-gray-800 flex items-center">
            <i class="fas fa-file-alt text-blue-500 mr-3"></i>
            記事詳細
        </h1>
        <a href="/articles" class="text-blue-500 hover:text-blue-700 font-semibold transition duration-300">
            <i class="fas fa-arrow-left mr-1"></i> 一覧に戻る
        </a>
    </div>

    <h2 class="text-2xl font-semibold text-gray-700 mb-4">
        <?= htmlspecialchars($article['title'] ?? 'タイトルなし') ?>
    </h2>
    <p class="text-sm text-gray-500 mb-4">
        <i class="far fa-calendar-alt mr-1"></i>
        作成日: <?= htmlspecialchars($article['created_at'] ?? '日付なし') ?>
    </p>

    <div class="prose max-w-none text-gray-700 leading-relaxed">
        <?= nl2br(htmlspecialchars($article['body'] ?? '内容なし')) ?>
    </div>
</div>

<?php
// コメントビューファイルをインクルードし、必要な変数を渡す
include __DIR__ . '/../comments/_form.php';
?>