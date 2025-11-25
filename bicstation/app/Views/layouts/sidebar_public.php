<?php
// app/Views/layouts/sidebar_public.php
?>
<div class="card">
    <div class="card-header">
        <i class="fas fa-bars me-2"></i>メニュー
    </div>
    <div class="card-body p-0">
        <div class="accordion accordion-flush" id="sidebarAccordion">
            <div class="accordion-item">
                <h2 class="accordion-header" id="flush-headingOne">
                    <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#flush-collapseOne" aria-expanded="false" aria-controls="flush-collapseOne">
                        <i class="fas fa-microchip me-2"></i>CPUで選ぶ
                    </button>
                </h2>
                <div id="flush-collapseOne" class="accordion-collapse collapse" aria-labelledby="flush-headingOne" data-bs-parent="#sidebarAccordion">
                    <div class="accordion-body p-0">
                        <ul class="list-group list-group-flush">
                            <li class="list-group-item"><a href="/products?cpu=intel" class="text-decoration-none">Intel Core i</a></li>
                            <li class="list-group-item"><a href="/products?cpu=amd" class="text-decoration-none">AMD Ryzen</a></li>
                        </ul>
                    </div>
                </div>
            </div>
            <div class="accordion-item">
                <h2 class="accordion-header" id="flush-headingTwo">
                    <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#flush-collapseTwo" aria-expanded="false" aria-controls="flush-collapseTwo">
                        <i class="fas fa-laptop-code me-2"></i>用途で選ぶ
                    </button>
                </h2>
                <div id="flush-collapseTwo" class="accordion-collapse collapse" aria-labelledby="flush-headingTwo" data-bs-parent="#sidebarAccordion">
                    <div class="accordion-body p-0">
                        <ul class="list-group list-group-flush">
                            <li class="list-group-item"><a href="/products?use=gaming" class="text-decoration-none">ゲーミング</a></li>
                            <li class="list-group-item"><a href="/products?use=business" class="text-decoration-none">ビジネス・事務</a></li>
                            <li class="list-group-item"><a href="/products?use=creator" class="text-decoration-none">クリエイティブ</a></li>
                        </ul>
                    </div>
                </div>
            </div>
            <div class="accordion-item">
                <h2 class="accordion-header" id="flush-headingPrice">
                    <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#flush-collapsePrice" aria-expanded="false" aria-controls="flush-collapsePrice">
                        <i class="fas fa-yen-sign me-2"></i>価格帯で選ぶ
                    </button>
                </h2>
                <div id="flush-collapsePrice" class="accordion-collapse collapse" aria-labelledby="flush-headingPrice" data-bs-parent="#sidebarAccordion">
                    <div class="accordion-body p-0">
                        <ul class="list-group list-group-flush">
                            <li class="list-group-item"><a href="/products?price=low" class="text-decoration-none">〜10万円</a></li>
                            <li class="list-group-item"><a href="/products?price=mid" class="text-decoration-none">10万円〜20万円</a></li>
                            <li class="list-group-item"><a href="/products?price=high" class="text-decoration-none">20万円〜</a></li>
                        </ul>
                    </div>
                </div>
            </div>
            <div class="accordion-item">
                <h2 class="accordion-header" id="flush-headingTest">
                    <button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#flush-collapseTest" aria-expanded="false" aria-controls="flush-collapseTest">
                        <i class="fas fa-yen-sign me-2"></i>テスト
                    </button>
                </h2>
                <div id="flush-collapseTest" class="accordion-collapse collapse" aria-labelledby="flush-headingTest" data-bs-parent="#sidebarAccordion">
                    <div class="accordion-body p-0">
                        <ul class="list-group list-group-flush">
                            <li class="list-group-item"><a href="/articles" class="text-decoration-none">記事一覧</a></li>
                            <li class="list-group-item"><a href="/banners" class="text-decoration-none">バナー一覧</a></li>
                            <li class="list-group-item"><a href="/products" class="text-decoration-none">製品一覧</a></li>
                        </ul>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>