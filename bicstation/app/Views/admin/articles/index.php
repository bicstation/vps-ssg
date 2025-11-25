<?php
// app/Views/admin/articles/index.php
?>

<div class="container mt-5">
    <h1 class="mb-4">記事一覧</h1>
    <a href="/admin/articles/create" class="btn btn-primary mb-3">
        <i class="fas fa-plus-circle me-2"></i>新規記事作成
    </a>

    <?php if (empty($articles)): ?>
        <div class="alert alert-info" role="alert">
            記事はまだありません。
        </div>
    <?php else: ?>
        <div class="table-responsive">
            <table class="table table-striped table-hover">
                <thead class="table-dark">
                    <tr>
                        <th scope="col">#ID</th>
                        <th scope="col">タイトル</th>
                        <th scope="col">カテゴリ</th>
                        <th scope="col">作成日時</th>
                        <th scope="col">アクション</th>
                    </tr>
                </thead>
                <tbody>
                    <?php foreach ($articles as $article): ?>
                        <tr>
                            <th scope="row"><?= htmlspecialchars($article['id']) ?></th>
                            <td><?= htmlspecialchars($article['title']) ?></td>
                            <td><?= htmlspecialchars($article['category_name'] ?? '未分類') ?></td>
                            <td><?= htmlspecialchars($article['created_at']) ?></td>
                            <td>
                                <a href="/admin/articles/show/<?= $article['id'] ?>" class="btn btn-sm btn-info me-2" title="表示">
                                    <i class="fas fa-eye"></i>
                                </a>
                                <a href="/admin/articles/edit/<?= $article['id'] ?>" class="btn btn-sm btn-warning me-2" title="編集">
                                    <i class="fas fa-edit"></i>
                                </a>
                                <form action="/admin/articles/destroy/<?= $article['id'] ?>" method="POST" onsubmit="return confirm('本当に削除しますか？');" class="d-inline">
                                    <button type="submit" class="btn btn-sm btn-danger" title="削除">
                                        <i class="fas fa-trash-alt"></i>
                                    </button>
                                </form>
                            </td>
                        </tr>
                    <?php endforeach; ?>
                </tbody>
            </table>
        </div>
    <?php endif; ?>
</div>
