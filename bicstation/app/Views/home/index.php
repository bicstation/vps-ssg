<div class="jumbotron text-center bg-light p-5 rounded-3 mb-4">
    <h1 class="display-4"><?php echo htmlspecialchars($page_heading ?? '見出し'); ?></h1>
    <p class="lead"><?php echo htmlspecialchars($page_message ?? 'メッセージ'); ?></p>
    <hr class="my-4">
    <p>最新の高性能PCからコストパフォーマンスに優れたモデルまで、あなたのニーズに合った一台を見つけましょう。</p>
    <a class="btn btn-primary btn-lg" href="/products" role="button">商品一覧を見る</a>
</div>

<div class="row">
    <div class="col-md-4 mb-4">
        <div class="card h-100">
            <img src="https://via.placeholder.com/300x200?text=Gaming+PC" class="card-img-top" alt="ゲーミングPC">
            <div class="card-body">
                <h5 class="card-title">ゲーミングPC</h5>
                <p class="card-text">最新ゲームを快適にプレイするための高性能モデル。</p>
                <a href="/products?category=gaming" class="btn btn-outline-primary">詳細を見る</a>
            </div>
        </div>
    </div>
    <div class="col-md-4 mb-4">
        <div class="card h-100">
            <img src="https://via.placeholder.com/300x200?text=Business+PC" class="card-img-top" alt="ビジネスPC">
            <div class="card-body">
                <h5 class="card-title">ビジネスPC</h5>
                <p class="card-text">オフィスワークからリモートワークまで、ビジネスを加速する一台。</p>
                <a href="/products?category=business" class="btn btn-outline-primary">詳細を見る</a>
            </div>
        </div>
    </div>
    <div class="col-md-4 mb-4">
        <div class="card h-100">
            <img src="https://via.placeholder.com/300x200?text=Creator+PC" class="card-img-top" alt="クリエイターPC">
            <div class="card-body">
                <h5 class="card-title">クリエイターPC</h5>
                <p class="card-text">動画編集やグラフィックデザインに最適なパワフルなPC。</p>
                <a href="/products?category=creator" class="btn btn-outline-primary">詳細を見る</a>
            </div>
        </div>
    </div>
</div>
