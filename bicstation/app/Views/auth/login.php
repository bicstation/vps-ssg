<div class="row justify-content-center">
    <div class="col-md-6">
        <div class="card shadow-sm">
            <div class="card-header bg-success text-white text-center">
                <h3 class="mb-0"><i class="fas fa-sign-in-alt me-2"></i><?php echo htmlspecialchars($page_heading ?? 'ログイン'); ?></h3>
            </div>
            <div class="card-body p-4">
                <p class="text-center text-muted mb-4"><?php echo htmlspecialchars($page_message ?? ''); ?></p>

                <?php if (!empty($errors)): ?>
                    <div class="alert alert-danger" role="alert">
                        <ul class="mb-0">
                            <?php foreach ($errors as $error): ?>
                                <li><?php echo htmlspecialchars($error); ?></li>
                            <?php endforeach; ?>
                        </ul>
                    </div>
                <?php endif; ?>

                <?php if (!empty($success_message)): ?>
                    <div class="alert alert-success" role="alert">
                        <?php echo htmlspecialchars($success_message); ?>
                    </div>
                <?php endif; ?>

                <form action="/login" method="POST">
                    <div class="mb-3">
                        <label for="identifier" class="form-label">ユーザー名 または メールアドレス</label>
                        <input type="text" class="form-control" id="identifier" name="identifier" value="<?php echo htmlspecialchars($old_identifier ?? ''); ?>" required autofocus>
                    </div>
                    <div class="mb-4">
                        <label for="password" class="form-label">パスワード</label>
                        <input type="password" class="form-control" id="password" name="password" required>
                    </div>
                    <div class="d-grid gap-2">
                        <button type="submit" class="btn btn-success btn-lg"><i class="fas fa-sign-in-alt me-2"></i>ログイン</button>
                    </div>
                </form>
                <div class="text-center mt-3">
                    アカウントをお持ちでないですか？ <a href="/register" class="text-decoration-none">新規登録はこちら</a>
                </div>
            </div>
        </div>
    </div>
</div>