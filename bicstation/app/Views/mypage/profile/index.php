<?php
// public_html/app/Views/profile/index.php

// コントローラーから渡されたデータを表示
$username = htmlspecialchars($user['name'] ?? 'ゲスト');
$email = htmlspecialchars($user['email'] ?? '情報なし');
$role = htmlspecialchars($user['role'] ?? '一般ユーザー');
$userId = htmlspecialchars($user['id'] ?? '');

// フォームのバリデーションエラーメッセージや成功メッセージをセッションから取得
$errors = $_SESSION['errors'] ?? [];
$successMessage = $_SESSION['success_message'] ?? '';

// セッションのメッセージを一度だけ表示し、クリアする
unset($_SESSION['errors']);
unset($_SESSION['success_message']);
?>

<h1 class="mb-4">プロフィール編集</h1>

<?php if ($successMessage): ?>
    <div class="alert alert-success" role="alert">
        <?php echo $successMessage; ?>
    </div>
<?php endif; ?>

<div class="card shadow-sm">
    <div class="card-header bg-primary text-white">
        <h5 class="mb-0">アカウント情報</h5>
    </div>
    <div class="card-body">
        <form action="/profile/update" method="POST">
            <input type="hidden" name="user_id" value="<?php echo $userId; ?>">
            <div class="mb-3">
                <label for="username" class="form-label">ユーザー名</label>
                <input type="text" class="form-control <?php echo isset($errors['username']) ? 'is-invalid' : ''; ?>" id="username" name="username" value="<?php echo $username; ?>" required>
                <?php if (isset($errors['username'])): ?>
                    <div class="invalid-feedback">
                        <?php echo htmlspecialchars($errors['username']); ?>
                    </div>
                <?php endif; ?>
            </div>
            <div class="mb-3">
                <label for="email" class="form-label">メールアドレス</label>
                <input type="email" class="form-control <?php echo isset($errors['email']) ? 'is-invalid' : ''; ?>" id="email" name="email" value="<?php echo $email; ?>" required>
                <?php if (isset($errors['email'])): ?>
                    <div class="invalid-feedback">
                        <?php echo htmlspecialchars($errors['email']); ?>
                    </div>
                <?php endif; ?>
            </div>
            <hr>
            <div class="mb-3">
                <label for="new_password" class="form-label">新しいパスワード</label>
                <input type="password" class="form-control <?php echo isset($errors['password']) ? 'is-invalid' : ''; ?>" id="new_password" name="new_password">
                <div class="form-text">パスワードを変更する場合のみ入力してください。</div>
                <?php if (isset($errors['password'])): ?>
                    <div class="invalid-feedback">
                        <?php echo htmlspecialchars($errors['password']); ?>
                    </div>
                <?php endif; ?>
            </div>
            <button type="submit" class="btn btn-primary">変更を保存</button>
            <a href="/mypage" class="btn btn-secondary">戻る</a>
        </form>
    </div>
</div>