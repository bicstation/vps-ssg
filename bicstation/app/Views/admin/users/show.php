<div class="container mt-5">
    <div class="d-flex justify-content-between align-items-center mb-4">
        <h1 class="h3"><i class="fas fa-users me-2"></i>ユーザー一覧</h1>
        <a href="/admin/users/create" class="btn btn-primary"><i class="fas fa-user-plus me-2"></i>新規追加</a>
    </div>

    <!-- 検索フォーム -->
    <div class="card mb-4 shadow-sm">
        <div class="card-body">
            <form action="/admin/users" method="GET" class="row g-3 align-items-center">
                <div class="col-md-5">
                    <input type="text" name="search" class="form-control" placeholder="ユーザー名、メールアドレスで検索..." value="<?php echo htmlspecialchars($_GET['search'] ?? ''); ?>">
                </div>
                <div class="col-md-3">
                    <button type="submit" class="btn btn-dark w-100"><i class="fas fa-search me-2"></i>検索</button>
                </div>
                <div class="col-md-3">
                    <a href="/admin/users" class="btn btn-outline-secondary w-100">リセット</a>
                </div>
            </form>
        </div>
    </div>

    <!-- ユーザー一覧テーブル -->
    <div class="card shadow-sm">
        <div class="card-body">
            <div class="table-responsive">
                <table class="table table-hover table-striped">
                    <thead class="table-light">
                        <tr>
                            <th scope="col">ID</th>
                            <th scope="col">ユーザー名</th>
                            <th scope="col">メールアドレス</th>
                            <th scope="col">作成日</th>
                            <th scope="col" class="text-center">操作</th>
                        </tr>
                    </thead>
                    <tbody>
                        <?php if (!empty($users)): ?>
                            <?php foreach ($users as $user): ?>
                                <tr>
                                    <td><?php echo htmlspecialchars($user['id'] ?? ''); ?></td>
                                    <td><?php echo htmlspecialchars($user['name'] ?? ''); ?></td>
                                    <td><?php echo htmlspecialchars($user['email'] ?? ''); ?></td>
                                    <td><?php echo htmlspecialchars($user['created_at'] ?? ''); ?></td>
                                    <td class="text-center">
                                        <a href="/admin/users/show/<?php echo htmlspecialchars($user['id'] ?? ''); ?>" class="btn btn-sm btn-info text-white me-2"><i class="fas fa-eye"></i></a>
                                        <a href="/admin/users/edit/<?php echo htmlspecialchars($user['id'] ?? ''); ?>" class="btn btn-sm btn-success me-2"><i class="fas fa-edit"></i></a>
                                        <form action="/admin/users/destroy/<?php echo htmlspecialchars($user['id'] ?? ''); ?>" method="POST" class="d-inline" onsubmit="return confirm('本当に削除しますか？');">
                                            <button type="submit" class="btn btn-sm btn-danger"><i class="fas fa-trash-alt"></i></button>
                                        </form>
                                    </td>
                                </tr>
                            <?php endforeach; ?>
                        <?php else: ?>
                            <tr>
                                <td colspan="5" class="text-center text-muted">ユーザーは見つかりませんでした。</td>
                            </tr>
                        <?php endif; ?>
                    </tbody>
                </table>
            </div>

            <!-- ページネーション -->
            <nav aria-label="Page navigation">
                <ul class="pagination justify-content-center">
                    <!-- ここにページネーションのループ処理が入ります -->
                    <?php if ($pagination['prev_page_url']): ?>
                        <li class="page-item"><a class="page-link" href="<?php echo htmlspecialchars($pagination['prev_page_url']); ?>">前へ</a></li>
                    <?php endif; ?>
                    <?php if ($pagination['next_page_url']): ?>
                        <li class="page-item"><a class="page-link" href="<?php echo htmlspecialchars($pagination['next_page_url']); ?>">次へ</a></li>
                    <?php endif; ?>
                </ul>
            </nav>
        </div>
    </div>
</div>
