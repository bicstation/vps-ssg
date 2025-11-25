<?php
// app/Views/layouts/default.php

// ヘッダー部分を読み込み
include __DIR__ . '/header.php';

// 管理者ページかどうかを判定
$isAdmin = is_admin_page();

?>

<?php if ($isAdmin): ?>
    <?php include __DIR__ . '/sidebar_admin.php'; ?>
    <main class="main-content-admin">
        <div class="container-fluid">
            <?php echo $content; ?>
        </div>
    </main>
<?php else: ?>
    <main class="flex-grow-1 py-4">
        <div class="container">
            <div class="row">
                <div class="col-md-3">
                    <?php include __DIR__ . '/sidebar_public.php'; ?>
                </div>
                <div class="col-md-9">
                    <?php echo $content; ?>
                </div>
            </div>
        </div>
    </main>
<?php endif; ?>

<?php
// フッター部分を読み込み
include __DIR__ . '/footer.php';
?>