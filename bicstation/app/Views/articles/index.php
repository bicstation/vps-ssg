<?php
// public_html/app/Views/articles/index.php
?>
<div class="bg-white shadow-lg rounded-lg p-6 max-w-4xl w-full my-4">
    <div class="flex items-center justify-between mb-6">
        <h1 class="text-3xl font-bold text-gray-800 flex items-center">
            <i class="fas fa-newspaper text-blue-500 mr-3"></i>
            記事一覧
        </h1>
        <a href="/admin/articles" class="text-blue-500 hover:text-blue-700 font-semibold transition duration-300">
            <i class="fas fa-lock mr-1"></i> 管理画面へ
        </a>
    </div>

    <div class="space-y-4">
        <?php foreach ($articles as $article): ?>
            <div class="p-4 bg-gray-50 rounded-lg border border-gray-200 hover:bg-gray-100 transition duration-300">
                <a href="/articles/show/<?= htmlspecialchars($article['id'] ?? '') ?>" class="block">
                    <h3 class="text-xl font-semibold text-gray-700 mb-1">
                        <?= htmlspecialchars($article['title'] ?? 'タイトルなし') ?>
                    </h3>
                    <p class="text-sm text-gray-500">
                        <i class="far fa-calendar-alt mr-1"></i>
                        作成日: <?= htmlspecialchars($article['created_at'] ?? '日付なし') ?>
                    </p>
                </a>
            </div>
        <?php endforeach; ?>
    </div>
</div>