<?php
// 現在のバナーに設定されているカテゴリの親カテゴリIDを事前に取得
// これにより、親カテゴリのプルダウンメニューでの選択状態を効率的に判断できます。
$selected_parent_id = null;
$selected_child_id = $banner['category_id'] ?? null;

// 親カテゴリと子カテゴリを事前に分類
$parent_categories = [];
$child_categories = [];
if (isset($categories)) {
    foreach ($categories as $cat) {
        // parent_idがNULLまたは0の場合を親カテゴリとみなす
        if ($cat['parent_id'] === NULL || $cat['parent_id'] == 0) {
            $parent_categories[] = $cat;
        } else {
            $child_categories[] = $cat;
        }
    }
}

// 選択されている子カテゴリから親カテゴリIDを特定
if ($selected_child_id) {
    foreach ($child_categories as $child_cat) {
        if ($child_cat['id'] == $selected_child_id) {
            $selected_parent_id = $child_cat['parent_id'];
            break;
        }
    }
}
?>

<div class="container mt-5">
    <h1 class="h3 mb-4"><i class="fas fa-edit me-2"></i>バナー編集</h1>

    <div class="card shadow-sm">
        <div class="card-body">
            <!-- サーバーからのメッセージを動的に表示するコンテナ -->
            <div id="messages-container"></div>

            <form id="edit-banner-form" action="/admin/banners/update/<?php echo htmlspecialchars($banner['id'] ?? ''); ?>" method="POST">
                <div class="mb-3">
                    <label for="name" class="form-label">バナー名</label>
                    <input type="text" class="form-control" id="name" name="name" value="<?php echo htmlspecialchars($banner['name'] ?? ''); ?>" required>
                </div>
                <div class="mb-3">
                    <label for="image_url" class="form-label">画像URL</label>
                    <input type="url" class="form-control" id="image_url" name="image_url" value="<?php echo htmlspecialchars($banner['image_url'] ?? ''); ?>">
                </div>
                <div class="mb-3">
                    <label for="link_url" class="form-label">リンクURL</label>
                    <input type="url" class="form-control" id="link_url" name="link_url" value="<?php echo htmlspecialchars($banner['link_url'] ?? ''); ?>" required>
                </div>
                <div class="mb-3">
                    <label for="description" class="form-label">説明文</label>
                    <textarea class="form-control" id="description" name="description" rows="3"><?php echo htmlspecialchars($banner['description'] ?? ''); ?></textarea>
                </div>

                <!-- 親カテゴリ選択プルダウン -->
                <div class="mb-3">
                    <label for="parent_category" class="form-label">親カテゴリー</label>
                    <select class="form-select" id="parent_category" name="parent_category">
                        <option value="">親カテゴリを選択</option>
                        <?php foreach ($parent_categories as $cat): ?>
                            <option value="<?php echo htmlspecialchars($cat['id']); ?>"
                                <?php echo ($selected_parent_id !== null && $selected_parent_id == $cat['id']) ? 'selected' : ''; ?>>
                                <?php echo htmlspecialchars($cat['name']); ?>
                            </option>
                        <?php endforeach; ?>
                    </select>
                </div>
                <!-- 子カテゴリ選択プルダウン -->
                <div class="mb-3">
                    <label for="category_id" class="form-label">子カテゴリー</label>
                    <select class="form-select" id="category_id" name="category_id">
                        <option value="">子カテゴリを選択</option>
                        <?php foreach ($child_categories as $cat): ?>
                            <option value="<?php echo htmlspecialchars($cat['id']); ?>" data-parent-id="<?php echo htmlspecialchars($cat['parent_id']); ?>"
                                <?php echo ($selected_child_id !== null && $selected_child_id == $cat['id']) ? 'selected' : ''; ?>>
                                <?php echo htmlspecialchars($cat['name']); ?>
                            </option>
                        <?php endforeach; ?>
                    </select>
                </div>

                <div class="mb-3">
                    <button type="button" class="btn btn-info btn-sm" id="show-new-category-form-btn"><i class="fas fa-plus me-2"></i>新しいカテゴリを追加</button>
                </div>

                <div id="new-category-form" style="display: none;" class="card bg-light p-3 mb-4">
                    <h5>新規カテゴリ登録</h5>
                    <form id="new-category-form-inner" action="/admin/categories/create" method="POST">
                        <div class="mb-3">
                            <label for="new_category_name" class="form-label">カテゴリ名</label>
                            <input type="text" class="form-control" id="new_category_name" name="name">
                        </div>
                        <div class="mb-3">
                            <label for="new_category_parent" class="form-label">親カテゴリ</label>
                            <select class="form-select" id="new_category_parent" name="parent_id">
                                <option value="">親カテゴリとして登録</option>
                                <?php foreach ($parent_categories as $cat): ?>
                                    <option value="<?php echo htmlspecialchars($cat['id']); ?>">
                                        <?php echo htmlspecialchars($cat['name']); ?>
                                    </option>
                                <?php endforeach; ?>
                            </select>
                        </div>
                        <button type="submit" class="btn btn-success btn-sm"><i class="fas fa-plus me-2"></i>登録</button>
                    </form>
                    <div id="new-category-message" class="mt-2" style="display: none;"></div>
                </div>

                <div class="mb-3">
                    <label for="reward" class="form-label">報酬</label>
                    <input type="number" class="form-control" id="reward" name="reward" value="<?php echo htmlspecialchars($banner['reward'] ?? ''); ?>">
                </div>
                <div class="mb-3">
                    <label for="epc" class="form-label">EPC</label>
                    <input type="text" class="form-control" id="epc" name="epc" value="<?php echo htmlspecialchars($banner['epc'] ?? ''); ?>">
                </div>

                <button type="button" class="btn btn-primary" id="update-banner-button"><i class="fas fa-save me-2"></i>更新</button>
                <a href="/admin/banners" class="btn btn-secondary ms-2">キャンセル</a>
            </form>
        </div>
    </div>
</div>

<!-- 確認用モーダルダイアログ -->
<div class="modal fade" id="confirmationModal" tabindex="-1" aria-labelledby="confirmationModalLabel" aria-hidden="true">
    <div class="modal-dialog">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title" id="confirmationModalLabel">確認</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
            </div>
            <div class="modal-body">
                本当にこのバナー情報を更新しますか？
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">キャンセル</button>
                <button type="button" class="btn btn-primary" id="confirm-update-button">更新</button>
            </div>
        </div>
    </div>
</div>

<!-- 通信中スピナー用モーダル -->
<div class="modal fade" id="loadingModal" tabindex="-1" aria-labelledby="loadingModalLabel" aria-hidden="true" data-bs-backdrop="static" data-bs-keyboard="false">
    <div class="modal-dialog modal-dialog-centered">
        <div class="modal-content">
            <div class="modal-body text-center">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
                <p class="mt-2 mb-0">更新中...</p>
            </div>
        </div>
    </div>
</div>

<!-- PHPから初期値を渡し、外部JavaScriptファイルを読み込む -->
<script>
    // PHPで動的に生成された初期値をグローバル変数に代入
    window.initialChildValue = '<?php echo $banner['category_id'] ?? ''; ?>';
</script>
<script src="/js/dynamicCategory.js"></script>
