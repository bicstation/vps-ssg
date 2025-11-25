<div class="container mt-5">
    <h1 class="h3 mb-4"><i class="fas fa-plus-circle me-2"></i>新しいバナーの追加</h1>

    <div class="card shadow-sm">
        <div class="card-body">
            <?php if (!empty($errors)): ?>
                <div class="alert alert-danger" role="alert">
                    <ul>
                        <?php foreach ($errors as $error): ?>
                            <li><?php echo htmlspecialchars($error); ?></li>
                        <?php endforeach; ?>
                    </ul>
                </div>
            <?php endif; ?>

            <form action="/admin/banners/store" method="POST">
                <div class="mb-3">
                    <label for="name" class="form-label">バナー名</label>
                    <input type="text" class="form-control" id="name" name="name" required>
                </div>
                <div class="mb-3">
                    <label for="image_url" class="form-label">画像URL</label>
                    <input type="url" class="form-control" id="image_url" name="image_url">
                </div>
                <div class="mb-3">
                    <label for="link_url" class="form-label">リンクURL</label>
                    <input type="url" class="form-control" id="link_url" name="link_url" required>
                </div>
                <div class="mb-3">
                    <label for="description" class="form-label">説明文</label>
                    <textarea class="form-control" id="description" name="description" rows="3"></textarea>
                </div>

                <!-- ここからカテゴリ選択のプルダウンメニュー -->
                <div class="mb-3">
                    <label for="parent_category" class="form-label">親カテゴリー</label>
                    <select class="form-select" id="parent_category" name="parent_category">
                        <option value="">親カテゴリを選択</option>
                        <?php foreach ($categories as $cat): ?>
                            <?php if ($cat['parent_id'] === NULL): ?>
                                <option value="<?php echo htmlspecialchars($cat['id']); ?>">
                                    <?php echo htmlspecialchars($cat['name']); ?>
                                </option>
                            <?php endif; ?>
                        <?php endforeach; ?>
                    </select>
                </div>
                <div class="mb-3">
                    <label for="category_id" class="form-label">子カテゴリー</label>
                    <select class="form-select" id="category_id" name="category_id">
                        <option value="">子カテゴリを選択</option>
                        <?php foreach ($categories as $cat): ?>
                            <?php if ($cat['parent_id'] !== NULL): ?>
                                <option value="<?php echo htmlspecialchars($cat['id']); ?>" data-parent-id="<?php echo htmlspecialchars($cat['parent_id']); ?>">
                                    <?php echo htmlspecialchars($cat['name']); ?>
                                </option>
                            <?php endif; ?>
                        <?php endforeach; ?>
                    </select>
                </div>
                <!-- ここまでカテゴリ選択のプルダウンメニュー -->
                
                <div class="mb-3">
                    <label for="reward" class="form-label">報酬</label>
                    <input type="number" class="form-control" id="reward" name="reward">
                </div>
                <div class="mb-3">
                    <label for="epc" class="form-label">EPC</label>
                    <input type="text" class="form-control" id="epc" name="epc">
                </div>

                <button type="submit" class="btn btn-primary"><i class="fas fa-plus-circle me-2"></i>作成</button>
                <a href="/admin/banners" class="btn btn-secondary ms-2">キャンセル</a>
            </form>
        </div>
    </div>
</div>

<script>
    document.addEventListener('DOMContentLoaded', function() {
        const parentSelect = document.getElementById('parent_category');
        const childSelect = document.getElementById('category_id');
        const allChildOptions = Array.from(childSelect.options);

        // 初期表示時に子カテゴリをフィルタリング
        function filterChildCategories() {
            const selectedParentId = parentSelect.value;

            allChildOptions.forEach(option => {
                const parentId = option.dataset.parentId;
                if (selectedParentId === '' || parentId === selectedParentId) {
                    option.style.display = '';
                } else {
                    option.style.display = 'none';
                }
            });

            // 親カテゴリが変更された場合、子カテゴリの選択をリセット
            if (selectedParentId !== '') {
                childSelect.value = '';
            }
        }

        // 親カテゴリの変更イベントを監視
        parentSelect.addEventListener('change', filterChildCategories);

        // ページ読み込み時に一度実行して、初期状態を設定
        filterChildCategories();
    });
</script>
