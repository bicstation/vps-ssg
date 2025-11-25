<div class="container-fluid">
    <h1 class="mb-4"><?= htmlspecialchars($page_heading ?? 'ページ', ENT_QUOTES, 'UTF-8') ?></h1>
    <p class="text-muted"><?= htmlspecialchars($page_message ?? 'メッセージ', ENT_QUOTES, 'UTF-8') ?></p>

    <?php if (!empty($logs)): ?>
        <div class="card p-4">
            <div class="table-responsive">
                <table class="table table-hover align-middle">
                    <thead>
                        <tr>
                            <th><i class="bi bi-hash"></i> ID</th>
                            <th><i class="bi bi-person"></i> USER-ID</th>
                            <th><i class="bi bi-folder2-open"></i> パス</th>
                            <th><i class="bi bi-geo-alt"></i> IPアドレス</th>
                            <th><i class="bi bi-browser-chrome"></i> ユーザーエージェント</th>
                            <th><i class="bi bi-clock"></i> タイムスタンプ</th>
                        </tr>
                    </thead>
                    <tbody>
                        <?php foreach ($logs as $log): ?>
                            <tr>
                                <td><?= htmlspecialchars($log['id'] ?? '', ENT_QUOTES, 'UTF-8') ?></td>
                                <td><?= htmlspecialchars($log['user_id'] ?? 'ゲスト', ENT_QUOTES, 'UTF-8') ?></td>
                                <td class="text-wrap" style="max-width: 250px;"><?= htmlspecialchars($log['path'] ?? '', ENT_QUOTES, 'UTF-8') ?></td>
                                <td><?= htmlspecialchars($log['ip_address'] ?? '', ENT_QUOTES, 'UTF-8') ?></td>
                                <td><?= htmlspecialchars($log['user_agent'] ?? '', ENT_QUOTES, 'UTF-8') ?></td>
                                <td><?= htmlspecialchars($log['timestamp'] ?? '', ENT_QUOTES, 'UTF-8') ?></td>
                            </tr>
                        <?php endforeach; ?>
                    </tbody>
                </table>
            </div>

            <!-- ページネーションリンク -->
            <nav aria-label="Page navigation">
                <ul class="pagination">
                    <?php
                    $currentPage = $pager['current_page'] ?? 1;
                    $totalPages = $pager['total_pages'] ?? 1;
                    $visiblePages = 10;
                    $startPage = max(1, $currentPage - floor($visiblePages / 2));
                    $endPage = min($totalPages, $startPage + $visiblePages - 1);

                    if ($endPage - $startPage + 1 < $visiblePages) {
                        $startPage = max(1, $endPage - $visiblePages + 1);
                    }
                    ?>

                    <!-- 「前へ」リンク -->
                    <?php
                    $prevPage = $currentPage - 1;
                    $prevDisabled = ($prevPage < 1) ? 'disabled' : '';
                    ?>
                    <li class="page-item <?= $prevDisabled ?>">
                        <a class="page-link" href="?page=<?= $prevPage ?>" aria-label="Previous">
                            <i class="bi bi-chevron-left"></i> 前へ
                        </a>
                    </li>

                    <?php for ($i = $startPage; $i <= $endPage; $i++): ?>
                        <?php $activeClass = ($i == $currentPage) ? 'active' : ''; ?>
                        <li class="page-item <?= $activeClass ?>">
                            <a class="page-link" href="?page=<?= $i ?>"><?= $i ?></a>
                        </li>
                    <?php endfor; ?>

                    <!-- 「次へ」リンク -->
                    <?php
                    $nextPage = $currentPage + 1;
                    $nextDisabled = ($nextPage > $totalPages) ? 'disabled' : '';
                    ?>
                    <li class="page-item <?= $nextDisabled ?>">
                        <a class="page-link" href="?page=<?= $nextPage ?>" aria-label="Next">
                            次へ <i class="bi bi-chevron-right"></i>
                        </a>
                    </li>
                </ul>
            </nav>

        </div>
    <?php else: ?>
        <p class="text-center text-muted">アクセスログが見つかりませんでした。</p>
    <?php endif; ?>

</div>