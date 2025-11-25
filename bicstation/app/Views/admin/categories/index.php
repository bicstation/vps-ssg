<?php
// app/Views/admin/categories/index.php

/**
 * カテゴリを階層的に表示するためのヘルパー関数
 * @param array $categories 全カテゴリの配列
 * @param int|null $parentId 親カテゴリID (初期値はnull)
 * @param int $depth 階層の深さ (初期値は0)
 */
function displayCategories(array $categories, $parentId = null, int $depth = 0)
{
    $indent = str_repeat('　　', $depth);
    foreach ($categories as $category) {
        if ($category['parent_id'] == $parentId) {
            ?>
            <li class="list-group-item d-flex justify-content-between align-items-center">
                <div class="category-item" data-id="<?php echo $category['id']; ?>">
                    <span style="font-family: monospace;"><?php echo htmlspecialchars($indent); ?></span>
                    <?php echo htmlspecialchars($category['name']); ?>
                </div>
                <div>
                    <!-- 編集ボタン -->
                    <button class="btn btn-sm btn-outline-secondary me-2 edit-btn"
                        data-bs-toggle="modal"
                        data-bs-target="#editModal"
                        data-id="<?php echo $category['id']; ?>"
                        data-name="<?php echo htmlspecialchars($category['name']); ?>"
                        data-parent-id="<?php echo $category['parent_id'] ?? ''; ?>">
                        <i class="fas fa-edit"></i>
                    </button>
                    <!-- 削除ボタン -->
                    <form action="/admin/categories/destroy/<?php echo $category['id']; ?>" method="POST" class="d-inline">
                        <button type="submit" class="btn btn-sm btn-outline-danger" onclick="return confirm('本当にこのカテゴリを削除しますか？');">
                            <i class="fas fa-trash-alt"></i>
                        </button>
                    </form>
                </div>
            </li>
            <?php
            displayCategories($categories, $category['id'], $depth + 1);
        }
    }
}
?>

<h1 class="mb-4">カテゴリ管理</h1>

<!-- カテゴリ作成フォーム -->
<div class="card mb-4">
    <div class="card-header bg-primary text-white">
        新しいカテゴリを作成
    </div>
    <div class="card-body">
        <form action="/admin/categories/store" method="POST">
            <div class="mb-3">
                <label for="create-name" class="form-label">カテゴリ名</label>
                <input type="text" name="name" id="create-name" class="form-control" placeholder="カテゴリ名" required>
            </div>
            <div class="mb-3">
                <label for="create-parent" class="form-label">親カテゴリ</label>
                <select name="parent_id" id="create-parent" class="form-select">
                    <option value="">（親カテゴリなし）</option>
                    <?php foreach ($categories as $category): ?>
                        <option value="<?php echo $category['id']; ?>"><?php echo htmlspecialchars($category['name']); ?></option>
                    <?php endforeach; ?>
                </select>
            </div>
            <button type="submit" class="btn btn-primary">作成</button>
        </form>
    </div>
</div>

<!-- カテゴリ一覧 -->
<div class="card">
    <div class="card-header">
        カテゴリ一覧
    </div>
    <div class="card-body p-0">
        <?php if (!empty($categories)): ?>
            <ul class="list-group list-group-flush">
                <?php displayCategories($categories); ?>
            </ul>
        <?php else: ?>
            <p class="p-3 text-muted">カテゴリはまだありません。</p>
        <?php endif; ?>
    </div>
</div>

<!-- 編集モーダル -->
<div class="modal fade" id="editModal" tabindex="-1" aria-labelledby="editModalLabel" aria-hidden="true">
    <div class="modal-dialog">
        <div class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title" id="editModalLabel">カテゴリを編集</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
            </div>
            <form id="editForm" method="POST">
                <div class="modal-body">
                    <div class="mb-3">
                        <label for="edit-name" class="form-label">カテゴリ名</label>
                        <input type="text" class="form-control" id="edit-name" name="name" required>
                    </div>
                    <div class="mb-3">
                        <label for="edit-parent" class="form-label">親カテゴリ</label>
                        <select name="parent_id" id="edit-parent" class="form-select">
                            <option value="">（親カテゴリなし）</option>
                            <?php foreach ($categories as $category): ?>
                                <option value="<?php echo $category['id']; ?>"><?php echo htmlspecialchars($category['name']); ?></option>
                            <?php endforeach; ?>
                        </select>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">キャンセル</button>
                    <button type="submit" class="btn btn-primary">更新</button>
                </div>
            </form>
        </div>
    </div>
</div>

<script>
    document.addEventListener('DOMContentLoaded', function() {
        var editModal = document.getElementById('editModal');
        editModal.addEventListener('show.bs.modal', function (event) {
            var button = event.relatedTarget;
            var categoryId = button.getAttribute('data-id');
            var categoryName = button.getAttribute('data-name');
            var parentId = button.getAttribute('data-parent-id');
            
            var modalNameInput = editModal.querySelector('#edit-name');
            var modalParentSelect = editModal.querySelector('#edit-parent');
            var modalForm = editModal.querySelector('#editForm');

            modalNameInput.value = categoryName;
            modalParentSelect.value = parentId;
            modalForm.action = '/admin/categories/update/' + categoryId;

            // 編集中のカテゴリ自身を親カテゴリの選択肢から除外する
            Array.from(modalParentSelect.options).forEach(option => {
                if (option.value === categoryId) {
                    option.disabled = true;
                    option.style.display = 'none';
                } else {
                    option.disabled = false;
                    option.style.display = 'block';
                }
            });
        });
    });
</script>
