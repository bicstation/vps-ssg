# core/models.py

from django.db import models
from django.utils import timezone # Series モデルで datetime を使うため

# ==========================================================
# ★★★ 親テーブル (リレーションシップの「一」側) ★★★
# ==========================================================

# 1. Brand モデル（旧: メーカー）
class Brand(models.Model):
    name = models.CharField(max_length=255, unique=True, verbose_name="ブランド名")
    
    class Meta:
        verbose_name = "ブランド"
        verbose_name_plural = "ブランド"
    
    def __str__(self):
        return self.name
    
# 2. Cast モデル（旧: 出演者）
class Cast(models.Model):
    name = models.CharField(max_length=255, unique=True, verbose_name="出演者名")
    
    class Meta:
        verbose_name = "出演者"
        verbose_name_plural = "出演者"
    
    def __str__(self):
        return self.name

# 3. Label モデル（旧: レーベル）
class Label(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="レーベル名")
    
    class Meta:
        verbose_name = "レーベル"
        verbose_name_plural = "レーベル"
    
    def __str__(self):
        return self.name

# 4. Series モデル（旧: シリーズ）
class Series(models.Model):
    name = models.CharField(max_length=255, unique=True, verbose_name="シリーズ名")
    created_at = models.DateTimeField(default=timezone.now, verbose_name="作成日") 
    
    class Meta:
        verbose_name = "シリーズ"
        verbose_name_plural = "シリーズ"
    
    def __str__(self):
        return self.name

# 5. Tag モデル（旧: タグ）
class Tag(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="タグ名")
    
    class Meta:
        verbose_name = "タグ"
        verbose_name_plural = "タグ"
    
    def __str__(self):
        return self.name

# ==========================================================
# ★★★ Item モデル (リレーションシップの「多」側) ★★★
# ==========================================================
class Item(models.Model):
    # 基本フィールド
    product_id = models.CharField(max_length=50, unique=True, verbose_name="商品ID", default='0')
    title = models.CharField(max_length=255, verbose_name="タイトル")
    price = models.IntegerField(verbose_name="価格 (税込)", null=True, blank=True)
    release_date = models.DateField(verbose_name="配信日", null=True, blank=True)
    is_published = models.BooleanField(default=False, verbose_name="公開状態")
    
    # 詳細フィールド
    image_url = models.URLField(max_length=500, verbose_name="広告用画像URL", null=True, blank=True)

    # ★ 以下のフィールドを追加 ★
    affiliate_url = models.URLField(
        max_length=500, 
        null=True, 
        blank=True, 
        verbose_name="アフィリエイトリンク"
    )
    
    caption_count = models.IntegerField(verbose_name="キャプチャ画像数", default=0)
    comment = models.TextField(verbose_name="コメント", null=True, blank=True)
    runtime = models.IntegerField(verbose_name="収録時間(分)", null=True, blank=True) 
    category = models.CharField(max_length=255, verbose_name="カテゴリー名", null=True, blank=True)
    
    # ★★★ リレーションフィールド ★★★
    
    # 1. Brand (一対多)
    brand = models.ForeignKey(
        Brand,
        on_delete=models.SET_NULL, # Brandが消えてもItemは残る (nullを許容)
        null=True,
        blank=True,
        related_name='items',
        verbose_name="メーカー（ブランド）"
    )

    # 2. Label (一対多)
    label = models.ForeignKey(
        Label,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='items',
        verbose_name="レーベル"
    )
    
    # 3. Series (一対多)
    series = models.ForeignKey(
        Series,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='items',
        verbose_name="シリーズ"
    )

    # 4. Cast (多対多)
    cast = models.ManyToManyField(
        Cast,
        blank=True,
        related_name='items',
        verbose_name="出演者"
    )

    # 5. Tag (多対多)
    tags = models.ManyToManyField(
        Tag,
        blank=True,
        related_name='items',
        verbose_name="タグ"
    )


    class Meta:
        verbose_name = "作品"
        verbose_name_plural = "作品"
        ordering = ['-release_date']

    def __str__(self):
        return f"[{self.product_id}] {self.title}"