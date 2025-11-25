# /var/www/api.bic-saving.com/app/data/admin.py

from django.contrib import admin
from django.utils.safestring import mark_safe
from django.db.models import Count
from .models import (
    Product, 
    PrimaryCategory, 
    # SecondaryCategory はモデル統合によりインポートを削除
    ProductCategory, 
    # ProductSecondaryCategory はモデル統合によりインポートを削除
)

# ==============================================================================
# 1. Productモデルのためのインライン設定 (多対多の中間テーブル表示用)
# ==============================================================================

class ProductCategoryInline(admin.TabularInline):
    """Product編集画面でカテゴリ連携をインライン表示 (PrimaryCategoryに統合)"""
    model = ProductCategory
    fields = ('primary_category',)
    extra = 0
    verbose_name = 'カテゴリ連携' # 名称を統合
    verbose_name_plural = 'カテゴリ連携' # 名称を統合
    raw_id_fields = ('primary_category',)

# ★ 修正1: ProductSecondaryCategoryInline の定義を削除/コメントアウト
# class ProductSecondaryCategoryInline(admin.TabularInline):
#     # ...

# ==============================================================================
# 2. ProductAdmin: 商品データの管理画面設定
# ==============================================================================

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    # 一覧表示するフィールド
    list_display = (
        'manufacturer_name',
        'product_id', 
        'product_name', 
        'price',
        'display_categories', 
        'updated_at',
    )
    
    search_fields = ('product_name', 'product_id', 'manufacturer_name', 'sku')
    list_filter = ('manufacturer_id', 'updated_at')
    
    # ★ 修正2: inlines から ProductSecondaryCategoryInline を削除
    inlines = [ProductCategoryInline] 
    
    # 詳細画面のフィールド構成
    fieldsets = (
        ('基本情報', {
            'fields': ('manufacturer_id', 'manufacturer_name', 'product_id', 'product_name', 'sku'),
        }),
        ('価格・URL', {
            'fields': ('price', 'original_price', 'currency', 'product_url', 'image_url'),
        }),
        ('カテゴリ (Rawデータ)', {
            # ★ 修正3: secondary_category_text を削除 (PrimaryCategoryで統一)
            'fields': ('primary_category_text',),
        }),
        ('詳細', {
            'fields': ('description', 'keywords'),
        }),
        ('クーポン情報', {
            'fields': ('coupon_code', 'coupon_details', 'start_date', 'end_date'),
        }),
    )

    # 一覧表示用のカテゴリ連携カスタムメソッド
    def display_categories(self, obj):
        # 紐付いているカテゴリ名を取得 (PrimaryCategoryに統合)
        names = ", ".join(
            [pc.primary_category.name for pc in obj.productcategory_set.all()]
        )
        
        # 副カテゴリの表示ロジックは不要になりました
        output = f"カテゴリ: {names}"
        return mark_safe(output)

    display_categories.short_description = 'カテゴリ連携'

# ==============================================================================
# 3. CategoryAdmin: 階層化カテゴリマスタの管理画面設定
# ==============================================================================

@admin.register(PrimaryCategory)
class PrimaryCategoryAdmin(admin.ModelAdmin):
    # ★ 修正4: list_display に 'parent' を追加し、階層構造を表示
    list_display = ('name', 'parent', 'product_count', 'updated_at') 
    
    search_fields = ('name',)
    # ★ 修正5: parent でフィルタ可能に
    list_filter = ('parent',) 
    
    # ★ 修正6: 編集画面で親カテゴリを設定できるようにする
    fieldsets = (
        (None, {
            'fields': ('name', 'parent'), # 親カテゴリを設定
        }),
        ('集計情報', {
            'fields': ('product_count',),
            'classes': ('collapse',), # DBフィールドでない場合は必要に応じて
        }),
    )
    
    # 商品数カウントのロジックを再適用
    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        # リレーション名 'productcategory' を使用
        return queryset.annotate(
            _product_count=Count('productcategory', distinct=True)
        )

    def product_count(self, obj):
        return obj._product_count
    
    product_count.admin_order_field = '_product_count'
    product_count.short_description = '商品数'


# ★ 修正7: SecondaryCategoryAdmin の定義を削除/コメントアウト
# @admin.register(SecondaryCategory)
# class SecondaryCategoryAdmin(admin.ModelAdmin):
#     # ...
#     pass