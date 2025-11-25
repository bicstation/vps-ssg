<?php
// public_html/app/Views/banners/show.php
use App\Models\Comment;

// コメント対象のIDとタイプを取得
$commentableId = $banner['id'] ?? null;
$commentableType = 'banners'; // このページはバナーなので 'banners' を指定

// コメントを取得
if ($commentableId) {
    $comments = Comment::findByCommentable($commentableId, $commentableType);
} else {
    $comments = [];
}

// ユーザーがログインしているか確認
$isLoggedIn = isset($_SESSION['user_id']);
?>

<h1 class="mb-4 text-primary"><?php echo htmlspecialchars($banner['name'] ?? 'バナー名'); ?></h1>

<div class="row">
    <div class="col-md-6 mb-4">
        <?php if (!empty($banner['image_url'])): ?>
            <img src="<?php echo htmlspecialchars($banner['image_url']); ?>" class="img-fluid rounded shadow-sm" alt="<?php echo htmlspecialchars($banner['name']); ?>">
        <?php else: ?>
            <img src="https://via.placeholder.com/600x400?text=No+Image" class="img-fluid rounded shadow-sm" alt="画像なし">
        <?php endif; ?>
    </div>
    <div class="col-md-6 mb-4">
        <h3 class="mb-3">バナー概要</h3>
        <p class="lead"><?php echo nl2br(htmlspecialchars($banner['description'] ?? 'バナーの説明がありません。')); ?></p>
        <hr>

        <h4 class="mb-3">詳細情報</h4>
        <ul class="list-group list-group-flush mb-4">
            <li class="list-group-item d-flex justify-content-between align-items-center">
                <i class="fas fa-tag me-2 text-info"></i> カテゴリ
                <span><?php echo htmlspecialchars($banner['category'] ?? 'N/A'); ?></span>
            </li>
            <li class="list-group-item d-flex justify-content-between align-items-center">
                <i class="fas fa-coins me-2 text-warning"></i> 報酬
                <span><?php echo htmlspecialchars($banner['reward'] ?? 'N/A'); ?></span>
            </li>
            <li class="list-group-item d-flex justify-content-between align-items-center">
                <i class="fas fa-chart-line me-2 text-success"></i> EPC
                <span><?php echo htmlspecialchars($banner['epc'] ?? 'N/A'); ?></span>
            </li>
            <li class="list-group-item d-flex justify-content-between align-items-center">
                <i class="fas fa-calendar-alt me-2 text-muted"></i> 作成日
                <span><?php echo htmlspecialchars(date('Y-m-d H:i', strtotime($banner['created_at'] ?? ''))); ?></span>
            </li>
            <li class="list-group-item d-flex justify-content-between align-items-center">
                <i class="fas fa-clock me-2 text-muted"></i> 更新日
                <span><?php echo htmlspecialchars(date('Y-m-d H:i', strtotime($banner['updated_at'] ?? ''))); ?></span>
            </li>
        </ul>

        <?php if (!empty($banner['link_url'])): ?>
            <a href="<?php echo htmlspecialchars($banner['link_url']); ?>" target="_blank" rel="nofollow noopener" class="btn btn-success btn-lg w-100 py-3 mb-3 shadow">
                <i class="fas fa-external-link-alt me-2"></i> このバナーのサイトへ
            </a>
        <?php else: ?>
            <button class="btn btn-outline-secondary btn-lg w-100 py-3 mb-3" disabled>リンクなし</button>
        <?php endif; ?>

        <a href="/banners" class="btn btn-outline-primary w-100"><i class="fas fa-arrow-left me-2"></i> バナー一覧に戻る</a>
    </div>
</div>

<div class="mt-5 pt-4 border-top">
    <h3>このバナーに関するその他の情報</h3>
<?php
include __DIR__ . '/../comments/_form.php';
?>
</div>

