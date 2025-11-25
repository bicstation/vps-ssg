<?php
// public_html/app/Views/comments/_form.php

$errors = $_SESSION['errors'] ?? [];
$successMessage = $_SESSION['success_message'] ?? '';
unset($_SESSION['errors']);
unset($_SESSION['success_message']);
?>

<div class="comments-section mt-5">
    <h3>コメント</h3>
    <hr>

    <?php if (isset($comments) && !empty($comments)): ?>
        <ul class="list-group mb-4">
            <?php foreach ($comments as $comment): ?>
                <li class="list-group-item d-flex justify-content-between align-items-start">
                    <div class="ms-2 me-auto">
                        <div class="fw-bold"><?php echo htmlspecialchars($comment['username']); ?></div>
                        <?php echo nl2br(htmlspecialchars($comment['comment_text'])); ?>
                    </div>
                    <small class="text-muted"><?php echo htmlspecialchars($comment['created_at']); ?></small>
                </li>
            <?php endforeach; ?>
        </ul>
    <?php else: ?>
        <p class="text-muted">まだコメントはありません。</p>
    <?php endif; ?>

    <?php if ($isLoggedIn): ?>
        <div class="card shadow-sm">
            <div class="card-body">
                <h5 class="card-title">コメントを投稿する</h5>
                <form action="/comments/store" method="POST">
                    <input type="hidden" name="article_id" value="<?php echo htmlspecialchars($article['id'] ?? ''); ?>">
                    
                    <?php if ($successMessage): ?>
                        <div class="alert alert-success" role="alert">
                            <?php echo $successMessage; ?>
                        </div>
                    <?php endif; ?>
                    
                    <div class="mb-3">
                        <label for="comment_text" class="form-label">コメント</label>
                        <textarea class="form-control <?php echo isset($errors['comment_text']) ? 'is-invalid' : ''; ?>" id="comment_text" name="comment_text" rows="3" required></textarea>
                        <?php if (isset($errors['comment_text'])): ?>
                            <div class="invalid-feedback">
                                <?php echo htmlspecialchars($errors['comment_text']); ?>
                            </div>
                        <?php endif; ?>
                    </div>
                    <button type="submit" class="btn btn-primary">投稿する</button>
                </form>
            </div>
        </div>
    <?php else: ?>
        <div class="alert alert-info" role="alert">
            コメントを投稿するには <a href="/login" class="alert-link">ログイン</a> してください。
        </div>
    <?php endif; ?>
</div>