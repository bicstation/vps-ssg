# data/models.py

# ==============================================================================
# 📄 スクリプト説明: アプリケーションのデータベースモデル定義
# ==============================================================================
# 目的: 
#   このファイルは、アプリケーションのデータ構造（テーブルとリレーション）を定義する。
#   特に、Product（商品）、PrimaryCategory（カテゴリツリー）、Maker（メーカー）、
#   およびそれらの中間テーブルの定義を含む。
# 
# 修正点:
#   - Productモデルに domain_name フィールドを新規追加。
#   - Makerモデルを新規追加し、Productとリレーション。
#   - MerchantSourceモデルに domain_name フィールドを新規追加。
# ==============================================================================

from django.db import models
from django.db.models import UniqueConstraint, JSONField 
from django.utils import timezone

# ==============================================================================
# PrimaryCategory (カテゴリマスタ: 自己参照型で階層を定義)
# ==============================================================================
class PrimaryCategory(models.Model):
    """
    PrimaryCategory (共通カテゴリマスタ)
    LinkShareの主カテゴリと副カテゴリの全階層を保持する。
    """
    parent = models.ForeignKey(
        'self', 
        on_delete=models.SET_NULL, 
        related_name='children',
        null=True,
        blank=True,
        verbose_name="親カテゴリ"
    )
    
    name = models.CharField(max_length=255, verbose_name='カテゴリ名')
    
    product_count = models.IntegerField(default=0, verbose_name='商品数')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'
        unique_together = ('parent', 'name') 

    def __str__(self):
        return f'{self.name} ({self.product_count})'

# ==============================================================================
# Maker (メーカーマスタ: ★新規追加★)
# ==============================================================================
class Maker(models.Model):
    """
    Maker (メーカーマスタ)
    メーカー名と、URLに使用するスラッグを保持する。
    """
    name = models.CharField(max_length=255, unique=True, verbose_name='メーカー名')
    slug = models.SlugField(max_length=255, unique=True, verbose_name='スラッグ')
    product_count = models.IntegerField(default=0, verbose_name='商品数')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Maker'
        verbose_name_plural = 'Makers'

    def __str__(self):
        return f'{self.name} ({self.slug})'


# ==============================================================================
# Product (商品データ) - 本番マスタ (★修正あり★)
# ==============================================================================
class Product(models.Model):
    """
    Product (商品データ) - FTP/API統合後の最終的な本番マスタ
    """
    product_id = models.CharField(max_length=255, db_index=True, verbose_name='商品ID')
    manufacturer_id = models.CharField(max_length=50, db_index=True, verbose_name='マーチャントID')
    manufacturer_name = models.CharField(max_length=255, null=True, blank=True, verbose_name='マーチャント名')
    
    product_name = models.CharField(max_length=500, verbose_name='商品名')
    product_url = models.URLField(max_length=2000, verbose_name='商品URL')
    image_url = models.URLField(max_length=2000, null=True, blank=True, verbose_name='画像URL')
    description = models.TextField(null=True, blank=True, verbose_name='商品説明')
    
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='販売価格')
    original_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name='値引前価格')

    currency = models.CharField(max_length=10, null=True, blank=True, verbose_name='通貨単位')
    
    # 既存のカラム: データ移行のために保持
    primary_category_text = models.CharField(max_length=255, null=True, blank=True, verbose_name='旧・カテゴリテキスト')
    
    # 最終カテゴリへの外部キー
    final_category = models.ForeignKey(
        PrimaryCategory, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='final_products',
        verbose_name='最終カテゴリID'
    )
    
    # 【新規追加カラム】
    main_category_name = models.CharField(max_length=255, null=True, blank=True, db_index=True, verbose_name='主カテゴリ名')
    sub_category_text = models.TextField(null=True, blank=True, verbose_name='副カテゴリ階層テキスト')
    
    # ★★★ 【重要】アフィリエイトリンク変換用ドメイン名を追加 ★★★
    domain_name = models.CharField(
        max_length=255, 
        null=True, 
        blank=True, 
        verbose_name='リンク先ドメイン名'
    )
    # 【新規追加カラム 終わり】

    coupon_code = models.CharField(max_length=255, null=True, blank=True, verbose_name='クーポンコード')
    coupon_details = models.TextField(null=True, blank=True, verbose_name='クーポン詳細')
    start_date = models.DateField(null=True, blank=True, verbose_name='有効期間開始日')
    end_date = models.DateField(null=True, blank=True, verbose_name='有効期間終了日')
    
    keywords = models.TextField(null=True, blank=True, verbose_name='キーワード')
    sku = models.CharField(max_length=50, null=True, blank=True, verbose_name='SKU/製造品番')
    
    # ★修正: maker (ForeignKey) を追加し、テキストのmaker_nameから移行 ★
    maker = models.ForeignKey(
        Maker,
        on_delete=models.SET_NULL,
        null=True, 
        blank=True,
        related_name='products',
        verbose_name='メーカー'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Product'
        verbose_name_plural = 'Products'
        unique_together = ('product_id', 'manufacturer_id')

    def __str__(self):
        return f'{self.product_name} ({self.product_id})'

# ==============================================================================
# 1. FTP用ステージングテーブルの定義 (ProductFtpStaging) (★修正なし★)
# ==============================================================================
class ProductFtpStaging(models.Model):
    """
    FTP (Linkshare) から取得した製品データを一時的に格納するステージングテーブル。
    FTPのインポート元データを保持するため、maker_name (CharField) は維持。
    """
    product_id = models.CharField(max_length=255, db_index=True, verbose_name='製品ID (マーチャント内ユニーク)')
    manufacturer_id = models.CharField(max_length=50, db_index=True, verbose_name='マーチャントID')
    manufacturer_name = models.CharField(max_length=255, blank=True, null=True, verbose_name='マーチャント名')
    
    product_name = models.CharField(max_length=500, verbose_name="製品名")
    product_url = models.URLField(max_length=2000, verbose_name="製品URL")
    image_url = models.URLField(max_length=2000, blank=True, null=True, verbose_name="画像URL")
    description = models.TextField(blank=True, null=True, verbose_name="詳細説明")
    
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="販売価格")
    original_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, verbose_name="元の価格")

    currency = models.CharField(max_length=10, null=True, blank=True, verbose_name='通貨単位')
    
    primary_category_text = models.CharField(max_length=255, null=True, blank=True, verbose_name='旧・カテゴリテキスト')
    main_category_name = models.CharField(max_length=255, null=True, blank=True, db_index=True, verbose_name='主カテゴリ名')
    sub_category_text = models.TextField(null=True, blank=True, verbose_name='副カテゴリ階層テキスト')
    
    coupon_code = models.CharField(max_length=255, null=True, blank=True, verbose_name='クーポンコード')
    coupon_details = models.TextField(null=True, blank=True, verbose_name='クーポン詳細')
    start_date = models.DateField(null=True, blank=True, verbose_name='有効期間開始日')
    end_date = models.DateField(null=True, blank=True, verbose_name='有効期間終了日')
    
    keywords = models.TextField(null=True, blank=True, verbose_name='キーワード')
    sku = models.CharField(max_length=50, null=True, blank=True, verbose_name='SKU/製造品番')
    maker_name = models.CharField(max_length=255, null=True, blank=True, verbose_name='メーカー名 (CSVインデックス20)')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('product_id', 'manufacturer_id',) 
        verbose_name = "FTPステージング製品データ"
        verbose_name_plural = "FTPステージング製品データ"

    def __str__(self):
        return f"[FTP STG] {self.manufacturer_id}-{self.product_id}: {self.product_name}"


# ==============================================================================
# 2. API生データ用テーブルの定義 (ApiRawData)
# ==============================================================================
class ApiRawData(models.Model):
    """
    APIから取得した未加工のレスポンスJSONデータを格納するテーブル。
    """
    api_endpoint = models.CharField(max_length=255, verbose_name="取得元APIエンドポイント名または識別子", db_index=True)
    unique_key = models.CharField(max_length=512, db_index=True, verbose_name="データレコードを一意に識別するキー (例: APIが提供するID)")
    
    raw_json = models.JSONField(verbose_name="APIからの未加工JSONデータ") 
    
    is_processed = models.BooleanField(default=False, verbose_name="処理済みフラグ")
    processed_at = models.DateTimeField(blank=True, null=True, verbose_name="最終処理日時")
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('api_endpoint', 'unique_key',)
        verbose_name = "API生データ"
        verbose_name_plural = "API生データ"

    def __str__(self):
        return f"[API RAW] {self.api_endpoint} (Key: {self.unique_key})"


# ==============================================================================
# ProductCategory (カテゴリ リレーション)
# ==============================================================================
class ProductCategory(models.Model):
    """
    ProductとPrimaryCategoryの多対多リレーション (中間モデル)
    商品がカテゴリの各階層レベルに紐付けられる。
    """
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    primary_category = models.ForeignKey(PrimaryCategory, on_delete=models.CASCADE)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Product Category Link'
        verbose_name_plural = 'Product Category Links'
        unique_together = ('product', 'primary_category')

    def __str__(self):
        return f'{self.product.product_name} -> {self.primary_category.name}'

# ==============================================================================
# MerchantSource (MIDと取得元マスタ)
# ==============================================================================
class MerchantSource(models.Model):
    """
    マーチャントID (MID) ごとに、データの取得元 (FTP/API) を管理するマスタ。
    """
    SOURCE_CHOICES = [
        ('FTP', 'FTP接続'),
        ('API', 'API接続'),
        ('SKIP', 'スキップ')
    ]

    merchant_id = models.CharField(
        max_length=50, 
        unique=True, 
        db_index=True, 
        verbose_name='マーチャントID (MID)'
    )
    merchant_name = models.CharField(
        max_length=255, 
        blank=True, 
        null=True, 
        verbose_name='マーチャント名'
    )
    source = models.CharField(
        max_length=4, 
        choices=SOURCE_CHOICES, 
        default='FTP', 
        verbose_name='データソース'
    )
    
    # ★★★ 【新規追加】アフィリエイトリンク変換用ドメイン名を追加 ★★★
    domain_name = models.CharField(
        max_length=255, 
        unique=True, 
        null=True, 
        blank=True, 
        verbose_name='リンク先ドメイン名'
    )
    # ★★★ ---------------------------------------------------- ★★★
    
    last_synced_at = models.DateTimeField(
        auto_now=True, 
        verbose_name='最終同期日時'
    )
    
    # ★ 追加フィールド: 同期された製品件数
    product_count = models.IntegerField(
        default=0, 
        verbose_name='製品件数',
        help_text='FTP/API経由で最後に同期した製品の合計件数'
    )

    class Meta:
        verbose_name = 'Merchant Source'
        verbose_name_plural = 'Merchant Sources'

    def __str__(self):
        return f'{self.merchant_name} ({self.merchant_id}, {self.source}, {self.product_count}件)'