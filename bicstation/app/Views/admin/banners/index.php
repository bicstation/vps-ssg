   <style>
        body {
            background-color: #f0f2f5;
        }
        .container {
            max-width: 1200px;
        }
        .banner-thumbnail {
            width: 100px;
            height: 60px;
            object-fit: cover;
            border-radius: 8px;
            border: 1px solid #dee2e6;
        }
        .card {
            border-radius: 12px;
            border: none;
        }
        .btn-sm {
            padding: 0.25rem 0.5rem;
            font-size: 0.75rem;
        }
        .table > :not(caption) > * > * {
            padding: 1.25rem 1.5rem;
        }
        th, td {
            vertical-align: middle;
        }
    </style>

<div class="container mt-5">
    <div class="d-flex justify-content-between align-items-center mb-4">
        <h1 class="h3"><i class="fas fa-image me-2 text-primary"></i>バナー管理</h1>
        <a href="/admin/banners/create" class="btn btn-primary rounded-pill shadow-sm"><i class="fas fa-plus-circle me-2"></i>新しいバナーを追加</a>
    </div>

    <div class="card shadow-lg">
        <div class="card-body">
            <div class="table-responsive">
                <table class="table table-hover align-middle">
                    <thead class="table-light">
                        <tr>
                            <th scope="col">ID</th>
                            <th scope="col">バナー画像</th>
                            <th scope="col">バナー名</th>
                            <th scope="col">カテゴリ</th>
                            <th scope="col">アクション</th>
                        </tr>
                    </thead>
                    <tbody>
                        <?php if (empty($banners)): ?>
                            <tr>
                                <td colspan="6" class="text-center text-muted">まだバナーがありません。</td>
                            </tr>
                        <?php else: ?>
                            <?php foreach ($banners as $banner): ?>
                                <tr>
                                    <th scope="row"><?php echo htmlspecialchars($banner['id'] ?? ''); ?></th>
                                    <td>
                                        <a href="<?php echo htmlspecialchars($banner['link_url'] ?? ''); ?>" target="_blank"><img src="<?php echo htmlspecialchars($banner['image_url'] ?? ''); ?>" class="banner-thumbnail" alt="バナー画像"></a>
                                    </td>
                                    <td><a href="<?php echo htmlspecialchars($banner['link_url'] ?? ''); ?>" target="_blank"><?php echo htmlspecialchars($banner['name'] ?? ''); ?></a></td>
                                    <td><span class="badge bg-secondary"><?php echo htmlspecialchars($banner['category_name'] ?? ''); ?></span></td>
                                    <td>
                                        <a href="/admin/banners/edit/<?php echo htmlspecialchars($banner['id'] ?? ''); ?>" class="btn btn-sm btn-info text-white me-2"><i class="fas fa-edit"></i> 編集</a>
                                        <form action="/admin/banners/destroy/<?php echo htmlspecialchars($banner['id'] ?? ''); ?>" method="POST" class="d-inline" onsubmit="return confirm('本当に削除しますか？');">
                                            <button type="submit" class="btn btn-sm btn-danger"><i class="fas fa-trash-alt"></i> 削除</button>
                                        </form>
                                    </td>
                                </tr>
                            <?php endforeach; ?>
                        <?php endif; ?>
                    </tbody>
                </table>
            </div>
        </div>
    </div>
</div>