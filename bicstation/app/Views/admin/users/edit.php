<div class="container mt-5">
    <div class="d-flex justify-content-between align-items-center mb-4">
        <h1 class="h3"><i class="fas fa-user-edit me-2"></i>ユーザー編集</h1>
        <a href="/admin/users" class="btn btn-secondary"><i class="fas fa-arrow-left me-2"></i>戻る</a>
    </div>

    <div class="card shadow-sm">
        <div class="card-body">
            <form action="/admin/users/update/<?php echo htmlspecialchars($user['id'] ?? ''); ?>" method="POST">
                <div class="mb-3">
                    <label for="name" class="form-label">ユーザー名</label>
                    <input type="text" class="form-control" id="name" name="name" value="<?php echo htmlspecialchars($user['name'] ?? ''); ?>" required>
                </div>
                <div class="mb-3">
                    <label for="email" class="form-label">メールアドレス</label>
                    <input type="email" class="form-control" id="email" name="email" value="<?php echo htmlspecialchars($user['email'] ?? ''); ?>" required>
                </div>
                <div class="mb-3">
                    <label for="password" class="form-label">パスワード</label>
                    <input type="password" class="form-control" id="password" name="password" placeholder="変更しない場合は空欄" >
                </div>
                <button type="submit" class="btn btn-primary"><i class="fas fa-save me-2"></i>更新</button>
            </form>
        </div>
    </div>
</div>