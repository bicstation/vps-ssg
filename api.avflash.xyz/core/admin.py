# core/admin.py

from django.contrib import admin
# ★ すべてのモデルをインポート
from .models import Item, Brand, Cast, Label, Tag, Series 

# ===============================================
# 1. Item の管理画面設定 (すべてのリレーションを表示)
# ===============================================

@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    # 一覧画面に表示するフィールド (すべてのリレーションを含める)
    list_display = (
        'product_id', 
        'title', 
        'price', 
        'release_date', 
        'brand_name',     # Brand (ForeignKey)
        'label_name',     # Label (ForeignKey)
        'series_name',    # Series (ForeignKey)
        'display_cast',   # Cast (ManyToManyField)
        'display_tags',   # Tag (ManyToManyField)
        'is_published'
    )
    
    # 検索機能を追加するフィールド (リレーション先の名前で検索可能にする)
    search_fields = (
        'title', 'product_id', 
        'brand__name', 'cast__name', 
        'label__name', 'series__name', 'tags__name'
    )
    
    # フィルタ機能を追加するフィールド
    list_filter = ('release_date', 'brand', 'label', 'series', 'is_published')
    
    # 編集画面で多対多のリレーションを扱うための設定（操作しやすいようUI改善）
    filter_horizontal = ('cast', 'tags',) 

    # --- リレーション表示用のカスタムメソッド ---

    def brand_name(self, obj):
        return obj.brand.name if obj.brand else '-'
    brand_name.short_description = 'メーカー'

    def label_name(self, obj):
        return obj.label.name if obj.label else '-'
    label_name.short_description = 'レーベル'

    def series_name(self, obj):
        return obj.series.name if obj.series else '-'
    series_name.short_description = 'シリーズ'
    
    def display_cast(self, obj):
        # 最初の3人だけを表示
        return ", ".join([cast.name for cast in obj.cast.all()[:3]]) or '-'
    display_cast.short_description = '出演者'
    
    def display_tags(self, obj):
        # 最初の3つのタグだけを表示
        return ", ".join([tag.name for tag in obj.tags.all()[:3]]) or '-'
    display_tags.short_description = 'タグ'

# ===============================================
# 2. その他のモデルの管理画面登録
# ===============================================

@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

@admin.register(Cast)
class CastAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

@admin.register(Label)
class LabelAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)
    
@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

@admin.register(Series)
class SeriesAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at',)
    search_fields = ('name',)