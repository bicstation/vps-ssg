<div class="container mt-5">
    <div class="card shadow-sm">
        <div class="card-header bg-primary text-white">
            <h1 class="h4 mb-0">ユーザー管理</h1>
        </div>
        <div class="card-body">
            <!-- 成功/エラーメッセージの表示 -->
            <?php if (isset($_SESSION['message'])): ?>
                <div class="alert alert-success alert-dismissible fade show" role="alert">
                    <?= htmlspecialchars($_SESSION['message']); ?>
                    <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
                </div>
                <?php unset($_SESSION['message']); ?>
            <?php endif; ?>
            <?php if (isset($_SESSION['error'])): ?>
                <div class="alert alert-danger alert-dismissible fade show" role="alert">
                    <?= htmlspecialchars($_SESSION['error']); ?>
                    <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
                </div>
                <?php unset($_SESSION['error']); ?>
            <?php endif; ?>

            <!-- 新規ユーザー作成ボタン -->
            <div class="d-flex justify-content-end mb-3">
                <a href="/admin/users/create" class="btn btn-success">
                    <i class="fas fa-plus-circle me-2"></i> 新規ユーザー登録
                </a>
            </div>

            <!-- ユーザー一覧テーブル -->
            <?php if (!empty($users)): ?>
                <div class="table-responsive">
                    <table class="table table-hover table-striped">
                        <thead class="table-light">
                            <tr>
                                <th scope="col">ID</th>
                                <th scope="col">ユーザー名</th>
                                <th scope="col">メールアドレス</th>
                                <th scope="col">権限</th>
                                <th scope="col" class="text-center">操作</th>
                            </tr>
                        </thead>
                        <tbody>
                            <?php $counter = 1; ?>
                            <?php foreach ($users as $user): ?>
                                <tr>
                                    <th scope="row"><?= $counter++; ?></th>
                                    <td><?= htmlspecialchars($user['username']); ?></td>
                                    <td><?= htmlspecialchars($user['email']); ?></td>
                                    <td>
                                        <span class="badge rounded-pill <?= $user['role'] === 'admin' ? 'bg-danger' : 'bg-success'; ?>">
                                            <?= htmlspecialchars($user['role']); ?>
                                        </span>
                                    </td>
                                    <td class="text-center">
                                        <div class="btn-group" role="group">
                                            <!-- 編集ボタン -->
                                            <a href="/admin/users/edit/<?= htmlspecialchars($user['id']); ?>" class="btn btn-outline-primary btn-sm" title="編集">
                                                <i class="fas fa-edit"></i>
                                            </a>
                                            <!-- 削除フォーム -->
                                            <form action="/admin/users/destroy/<?= htmlspecialchars($user['id']); ?>" method="POST" onsubmit="return confirm('本当にこのユーザーを削除しますか？');" class="d-inline">
                                                <button type="submit" class="btn btn-outline-danger btn-sm" title="削除">
                                                    <i class="fas fa-trash-alt"></i>
                                                </button>
                                            </form>
                                        </div>
                                    </td>
                                </tr>
                            <?php endforeach; ?>
                        </tbody>
                    </table>
                </div>
            <?php else: ?>
                <div class="alert alert-info text-center" role="alert">
                    ユーザーはまだ登録されていません。<br>上記のボタンから新しいユーザーを登録してください。
                </div>
            <?php endif; ?>
        </div>
    </div>
</div>
