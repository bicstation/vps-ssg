<?php
// public_html/app/Views/admin/products/create.php
// このファイルは、新しい商品を追加するためのフォームを提供します。
// フォームの入力項目は、商品名、価格、説明、画像URL、スペック情報などです。
// フォームはBootstrapの検証機能を使用して、入力が必須のフィールドをチェックします。
?>

<h1 class="mb-4 text-primary">新しい商品を追加</h1>

<form action="/admin/products/store" method="POST" class="needs-validation" novalidate>
    <!-- 商品名 (必須) -->
    <div class="mb-3">
        <label for="name" class="form-label">商品名 <span class="text-danger">*</span></label>
        <input type="text" class="form-control" id="name" name="name" required placeholder="例: 最新型ゲーミングPC">
        <div class="invalid-feedback">
            商品名は必須です。
        </div>
    </div>
    
    <!-- 価格 (必須) -->
    <div class="mb-3">
        <label for="price" class="form-label">価格 <span class="text-danger">*</span></label>
        <div class="input-group">
            <span class="input-group-text">¥</span>
            <input type="number" class="form-control" id="price" name="price" required min="0" placeholder="例: 150000">
        </div>
        <div class="invalid-feedback">
            有効な価格を入力してください。
        </div>
    </div>
    
    <!-- 商品説明 -->
    <div class="mb-3">
        <label for="description" class="form-label">商品説明</label>
        <textarea class="form-control" id="description" name="description" rows="5" placeholder="商品の特徴、用途、おすすめポイントなどを詳しく記述してください。"></textarea>
    </div>
    
    <!-- 商品画像URL -->
    <div class="mb-3">
        <label for="image_url" class="form-label">商品画像URL</label>
        <input type="url" class="form-control" id="image_url" name="image_url" placeholder="例: https://example.com/images/product.jpg">
    </div>

    <!-- アフィリエイトリンク -->
    <div class="mb-3">
        <label for="affiliate_link" class="form-label">アフィリエイトリンク</label>
        <input type="url" class="form-control" id="affiliate_link" name="affiliate_link" placeholder="例: https://amazon.co.jp/product-link">
    </div>
    
    <!-- 主要スペック -->
    <hr class="my-4">
    <h4 class="mb-3 text-secondary">主要スペック (任意)</h4>
    <div class="row g-3">
        <div class="col-md-6 mb-3">
            <label for="cpu" class="form-label">CPU</label>
            <input type="text" class="form-control" id="cpu" name="cpu" placeholder="例: Intel Core i9-13900K">
        </div>
        <div class="col-md-6 mb-3">
            <label for="ram" class="form-label">メモリ (RAM)</label>
            <input type="text" class="form-control" id="ram" name="ram" placeholder="例: DDR5 32GB">
        </div>
        <div class="col-md-6 mb-3">
            <label for="storage" class="form-label">ストレージ</label>
            <input type="text" class="form-control" id="storage" name="storage" placeholder="例: 1TB SSD + 2TB HDD">
        </div>
        <div class="col-md-6 mb-3">
            <label for="gpu" class="form-label">GPU</label>
            <input type="text" class="form-control" id="gpu" name="gpu" placeholder="例: NVIDIA GeForce RTX 4080">
        </div>
        <div class="col-md-6 mb-3">
            <label for="category" class="form-label">カテゴリ</label>
            <input type="text" class="form-control" id="category" name="category" placeholder="例: ゲーミングPC">
        </div>
    </div>
    
    <!-- ボタン -->
    <div class="d-flex justify-content-start mt-4">
        <button type="submit" class="btn btn-primary me-2"><i class="fas fa-save me-2"></i>作成</button>
        <a href="/admin/products" class="btn btn-secondary"><i class="fas fa-arrow-left me-2"></i>キャンセル</a>
    </div>
</form>

<script>
    // Bootstrapのフォーム検証を有効にするJavaScript
    // フォーム送信時に必須フィールドが入力されているかを確認します。
    (function () {
        'use strict'
        var forms = document.querySelectorAll('.needs-validation')
        Array.prototype.slice.call(forms).forEach(function (form) {
            form.addEventListener('submit', function (event) {
                if (!form.checkValidity()) {
                    event.preventDefault()
                    event.stopPropagation()
                }
                form.classList.add('was-validated')
            }, false)
        })
    })()
</script>
