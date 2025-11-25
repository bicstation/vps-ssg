<?php
// app/Views/layouts/footer.php
?>
        </main>
        <footer class="bg-dark text-white-50 py-4 mt-auto">
            <div class="container">
                <div class="row">
                    <div class="col-md-4 mb-3 mb-md-0">
                        <h5><i class="fas fa-info-circle me-2"></i>ビックステーションについて</h5>
                        <p>このサイトは、レンタルサーバーで学ぶ自作MVCフレームワークのデモンストレーションとして、パソコンのアフィリエイトコンテンツを提供しています。</p>
                        <ul class="list-unstyled">
                            <li><a href="#" class="text-white-50 text-decoration-none"><i class="fas fa-sitemap me-1"></i>サイトマップ</a></li>
                            <li><a href="#" class="text-white-50 text-decoration-none"><i class="fas fa-shield-alt me-1"></i>プライバシーポリシー</a></li>
                        </ul>
                    </div>
                    <div class="col-md-4 mb-3 mb-md-0">
                        <h5><i class="fas fa-th-list me-2"></i>カテゴリー</h5>
                        <ul class="list-unstyled">
                            <li><a href="/products?category=gaming" class="text-white-50 text-decoration-none"><i class="fas fa-gamepad me-1"></i>ゲーミングPC</a></li>
                            <li><a href="/products?category=business" class="text-white-50 text-decoration-none"><i class="fas fa-briefcase me-1"></i>ビジネスPC</a></li>
                            <li><a href="/products?category=creator" class="text-white-50 text-decoration-none"><i class="fas fa-paint-brush me-1"></i>クリエイターPC</a></li>
                            <li><a href="/products" class="text-white-50 text-decoration-none"><i class="fas fa-box-open me-1"></i>全商品を見る</a></li>
                        </ul>
                    </div>
                    <div class="col-md-4">
                        <h5><i class="fas fa-headset me-2"></i>お問い合わせ</h5>
                        <ul class="list-unstyled">
                            <li><i class="fas fa-at me-1"></i>メール: info@example.com</li>
                            <li><i class="fas fa-phone me-1"></i>電話: 012-345-6789</li>
                            <li><i class="fas fa-clock me-1"></i>営業時間: 平日 9:00 - 17:00</li>
                        </ul>
                        <p class="mb-0"><i class="fas fa-copyright me-1"></i> <?php echo date('Y'); ?> ビックステーションPC. All rights reserved.</p>
                    </div>
                </div>
            </div>
        </footer>
    </div>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js" integrity="sha384-YvpcrYf0tY3lHB60NNkmXc5s9fDVZLESaAA55NDzOxhy9GkcIdslK1eN7N6jIeHz" crossorigin="anonymous"></script>
    <script src="/js/script.js"></script>
</body>
</html>