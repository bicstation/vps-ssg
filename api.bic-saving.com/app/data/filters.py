# /var/www/api.bic-saving.com/app/data/filters.py

import django_filters
from .models import Product # Productモデルをインポート

class ProductFilter(django_filters.FilterSet):
    # 'category' というクエリパラメータ名でリクエストを受け取る
    # final_category_id (PrimaryCategoryへの外部キーID) でフィルタリング
    category = django_filters.NumberFilter(
        field_name='final_category_id', 
        lookup_expr='exact',
        label='カテゴリID (?category=<id>)'
    )

    # ★修正/統合: 'maker' というクエリパラメータ名でリクエストを受け取る★
    # 'maker__slug' (Product -> Maker -> slug) でフィルタリング
    maker = django_filters.CharFilter(
        field_name='maker__slug', 
        lookup_expr='exact',
        label='メーカーのスラッグ (?maker=<slug>)'
    )
    
    # ★追加: カテゴリ名（完全一致）によるフィルタリング ★
    # Product.final_category (PrimaryCategory) の name フィールドを参照
    final_category_name = django_filters.CharFilter(
        field_name='final_category__name', 
        lookup_expr='exact',
        label='カテゴリの完全階層名 (?final_category_name=<階層名>)'
    )


    class Meta:
        model = Product
        # すべてのフィルタを明示的に指定する
        fields = [
            'category',
            'maker',
            'final_category_name', # ★カテゴリ名フィルタを追加★
            # 必要に応じて price_min, price_max などのカスタムフィールドを追加
        ]