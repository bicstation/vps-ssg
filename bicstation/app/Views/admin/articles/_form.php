<?php
// app/Views/admin/articles/_form.php

// `$categories`が存在することを確認
if (isset($categories)) {
    // 親カテゴリと子カテゴリを事前に分類
    $parent_categories = [];
    $child_categories = [];
    foreach ($categories as $cat) {
        // 親カテゴリはparent_idがnullまたは0
        if (!isset($cat['parent_id']) || $cat['parent_id'] === NULL || $cat['parent_id'] == 0) {
            $parent_categories[] = $cat;
        } else {
            // 子カテゴリはparent_idが存在
            $child_categories[] = $cat;
        }
    }
} else {
    $parent_categories = [];
    $child_categories = [];
}

// 既存の記事を編集する場合、選択されている子カテゴリの親カテゴリIDを取得
$selected_parent_id = null;
if (isset($article['category_id']) && !empty($child_categories)) {
    foreach ($child_categories as $cat) {
        if ($cat['id'] == $article['category_id']) {
            $selected_parent_id = $cat['parent_id'];
            break;
        }
    }
}
?>
<pre>
    <?php print_r($categories); ?>
</pre>
<form action="<?= $formAction ?>" method="post">
    <div class="mb-3">
        <label for="title" class="form-label">タイトル</label>
        <input type="text" class="form-control" id="title" name="title" value="<?= htmlspecialchars($article['title'] ?? '') ?>" required>
    </div>

    <div class="mb-3">
        <label for="body" class="form-label">本文</label>
        <textarea class="form-control" id="body" name="body" rows="10" required><?= htmlspecialchars($article['body'] ?? '') ?></textarea>
    </div>

    <!-- 親カテゴリ選択プルダウン -->
    <div class="mb-3">
        <label for="parent_category" class="form-label">親カテゴリ</label>
        <select class="form-select" id="parent_category" name="parent_category">
            <option value="">親カテゴリを選択</option>
            <?php foreach ($parent_categories as $cat) : ?>
                <option value="<?= htmlspecialchars($cat['id']); ?>"
                    <?= ($selected_parent_id !== null && $selected_parent_id == $cat['id']) ? 'selected' : ''; ?>>
                    <?= htmlspecialchars($cat['name']); ?>
                </option>
            <?php endforeach; ?>
        </select>
    </div>

    <!-- 子カテゴリ選択プルダウン -->
    <div class="mb-3">
        <label for="category_id" class="form-label">子カテゴリ</label>
        <select class="form-select" id="category_id" name="category_id" required>
            <option value="">子カテゴリを選択</option>
            <?php foreach ($child_categories as $cat) : ?>
                <?php
                // 子カテゴリのオプションにdata-parent-idを追加
                $selected = (isset($article['category_id']) && $article['category_id'] == $cat['id']) ? 'selected' : '';
                ?>
                <option value="<?= htmlspecialchars($cat['id']); ?>" data-parent-id="<?= htmlspecialchars($cat['parent_id']); ?>"
                    <?= $selected; ?>>
                    <?= htmlspecialchars($cat['name']); ?>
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
                    <?php foreach ($parent_categories as $cat) : ?>
                        <option value="<?= htmlspecialchars($cat['id']); ?>">
                            <?= htmlspecialchars($cat['name']); ?>
                        </option>
                    <?php endforeach; ?>
                </select>
            </div>
            <button type="submit" class="btn btn-success btn-sm"><i class="fas fa-plus me-2"></i>登録</button>
        </form>
        <div id="new-category-message" class="mt-2" style="display: none;"></div>
    </div>

    <button type="submit" class="btn btn-primary"><?= $buttonText ?></button>
    <a href="/admin/articles" class="btn btn-secondary ms-2">キャンセル</a>
</form>

<script>
document.addEventListener('DOMContentLoaded', function() {
    const parentCategorySelect = document.getElementById('parent_category');
    const childCategorySelect = document.getElementById('category_id');
    const allChildOptions = childCategorySelect.querySelectorAll('option');

    function updateChildCategories() {
        const selectedParentId = parentCategorySelect.value;
        let foundMatch = false;

        // 全ての子カテゴリを非表示にする
        allChildOptions.forEach(option => {
            option.style.display = 'none';
        });

        // "子カテゴリを選択" オプションは常に表示
        allChildOptions[0].style.display = '';

        // 選択された親カテゴリに対応する子カテゴリのみを表示する
        allChildOptions.forEach(option => {
            if (option.dataset.parentId === selectedParentId) {
                option.style.display = '';
                // 最初のマッチを自動選択
                if (!foundMatch) {
                    option.selected = true;
                    foundMatch = true;
                }
            }
        });

        // もし選択された親カテゴリに対応する子カテゴリがない場合、"子カテゴリを選択"を強制選択
        if (!foundMatch) {
            allChildOptions[0].selected = true;
        }
    }

    // ページ読み込み時の処理
    if (childCategorySelect.value) {
        // 既存の記事を編集する場合
        const selectedChildOption = childCategorySelect.querySelector(`option[value="${childCategorySelect.value}"]`);
        if (selectedChildOption) {
            const parentId = selectedChildOption.dataset.parentId;
            parentCategorySelect.value = parentId;
            updateChildCategories();
            childCategorySelect.value = selectedChildOption.value; // 元の子カテゴリを再選択
        }
    } else {
        // 新規作成の場合
        updateChildCategories();
    }

    // 親カテゴリが変更されたときに子カテゴリを更新するイベントリスナー
    parentCategorySelect.addEventListener('change', updateChildCategories);

});
</script>
