<?php
// public_html/app/Views/admin/products/index.php
// 管理者向け商品一覧ページ
?>

<h1 class="mb-4 text-primary">商品管理</h1>
<a href="/admin/products/create" class="btn btn-success mb-4"><i class="fas fa-plus-circle me-2"></i> 新しい商品を追加</a>

<div class="table-responsive">
    <table class="table table-hover table-striped shadow-sm">
        <thead class="bg-primary text-white">
            <tr>
                <th scope="col">ID</th>
                <th scope="col">画像</th>
                <th scope="col">商品名</th>
                <th scope="col">価格</th>
                <th scope="col" class="text-center">アクション</th>
            </tr>
        </thead>
        <tbody>
            <?php if (!empty($products)): ?>
                <?php foreach ($products as $product): ?>
                    <tr>
                        <th scope="row"><?php echo htmlspecialchars($product['id']); ?></th>
                        <td>
                            <?php if (!empty($product['image_url'])): ?>
                                <img src="<?php echo htmlspecialchars($product['image_url']); ?>" alt="<?php echo htmlspecialchars($product['name']); ?>" class="img-thumbnail" style="width: 80px;">
                            <?php else: ?>
                                <img src="https://via.placeholder.com/80x80?text=No+Image" alt="画像なし" class="img-thumbnail">
                            <?php endif; ?>
                        </td>
                        <td><?php echo htmlspecialchars($product['name']); ?></td>
                        <td>¥<?php echo number_format($product['price']); ?></td>
                        <td class="text-center">
                            <a href="/admin/products/show?id=<?php echo htmlspecialchars($product['id']); ?>" class="btn btn-sm btn-info me-2"><i class="fas fa-eye"></i></a>
                            <a href="/admin/products/edit?id=<?php echo htmlspecialchars($product['id']); ?>" class="btn btn-sm btn-warning me-2"><i class="fas fa-edit"></i></a>
                            <form action="/admin/products/destroy" method="POST" class="d-inline">
                                <input type="hidden" name="id" value="<?php echo htmlspecialchars($product['id']); ?>">
                                <button type="submit" class="btn btn-sm btn-danger" onclick="return confirm('本当に削除しますか？');"><i class="fas fa-trash-alt"></i></button>
                            </form>
                        </td>
                    </tr>
                <?php endforeach; ?>
            <?php else: ?>
                <tr>
                    <td colspan="5" class="text-center">商品がまだ登録されていません。</td>
                </tr>
            <?php endif; ?>
        </tbody>
    </table>
</div>

<a href="/" class="btn btn-secondary mt-3"><i class="fas fa-home me-2"></i> ホームに戻る</a>
