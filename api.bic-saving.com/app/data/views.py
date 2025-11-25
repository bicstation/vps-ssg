# /var/www/api.bic-saving.com/app/data/views.py

from rest_framework import viewsets
from rest_framework import generics
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Count 
from rest_framework.response import Response 
from rest_framework.views import APIView 
from rest_framework import status 
from rest_framework import exceptions # ★例外処理のために rest_framework.exceptions をインポート ★

# MerchantSourceモデルをインポートに追加
from .models import Product, PrimaryCategory, Maker, MerchantSource
# MerchantSourceSerializerをインポートに追加 (要作成)
from .serializers import ProductSerializer, CategorySerializer, MakerSerializer, MerchantSourceSerializer
from rest_framework.pagination import PageNumberPagination
from .filters import ProductFilter 

# ==============================================================================
# ページネーション設定 (変更なし)
# ==============================================================================
class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'limit'
    max_page_size = 100

# ==============================================================================
# MakerViewSet (メーカーリストAPI用) 🏭
# ==============================================================================
class MakerViewSet(viewsets.ReadOnlyModelViewSet):
    """
    GET /api/v1/makers/ でメーカーリストを提供します。
    """
    # Makerモデルの全オブジェクトを名前順で取得
    queryset = Maker.objects.all().order_by('name') 
    serializer_class = MakerSerializer
    # メーカーリストは全件返すことが多いため、ページネーションを無効化
    pagination_class = None 


# ==============================================================================
# MIDResolveView (ドメインからMIDを取得するAPI) 🔗
# ==============================================================================
class MIDResolveView(generics.RetrieveAPIView):
    """
    GET /api/v1/affiliate/mid-resolve?domain=<ドメイン名>
    クエリパラメータで指定されたドメイン名に対応するマーチャントID (MID) を返します。
    リクエストされたドメインの 'www.' を自動で削除し、検索を行います。
    """
    # querysetは使わず、get_objectでカスタム検索を行います
    queryset = MerchantSource.objects.all()
    serializer_class = MerchantSourceSerializer

    def get_object(self):
        # 1. クエリパラメータからドメイン名を取得
        domain = self.request.query_params.get('domain')

        if not domain:
            # 2. ドメイン名がない場合は400エラー
            raise exceptions.ParseError("Required query parameter 'domain' is missing.")

        # ★★★ 修正・追加: ドメイン名の正規化 (Python 3.8以前対応) ★★★
        # 'www.' が含まれていれば削除し、含まれていなければそのまま使用
        if domain.startswith('www.'):
            # 'www.' (4文字) をスライスして削除
            normalized_domain = domain[4:] 
        else:
            normalized_domain = domain
        # ★★★ 修正ここまで ★★★
        
        try:
            # 3. 正規化されたドメイン名でMerchantSourceを検索
            return MerchantSource.objects.get(domain_name=normalized_domain)
        except MerchantSource.DoesNotExist:
            # 4. 見つからない場合は404エラー
            raise exceptions.NotFound(detail=f"MID mapping not found for domain: {domain} (Normalized: {normalized_domain})")


# ==============================================================================
# ProductViewSet (商品一覧API) 🔎
# ==============================================================================
# 商品一覧と詳細を提供する ViewSet
class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """
    GET /api/v1/products/ で商品リストを提供します。
    Makerフィルタリング時は、関連するサブカテゴリとその件数をレスポンスに含めます。
    """
    # product_name が空ではない商品にフィルター
    queryset = Product.objects.filter(product_name__isnull=False).exclude(product_name='').order_by('id') 
    
    serializer_class = ProductSerializer
    pagination_class = StandardResultsSetPagination
    
    # ★★★ フィルタリング設定 (変更なし) ★★★
    filter_backends = [DjangoFilterBackend]
    filterset_class = ProductFilter 
    
    # ★★★ listメソッドをオーバーライドし、カテゴリ集計ロジックを追加 ★★★
    def list(self, request, *args, **kwargs):
        # 1. フィルタリングされたQuerySetを取得
        queryset = self.filter_queryset(self.get_queryset())
        
        # 2. カテゴリ集計の実行 (メーカーフィルタが適用されているかを確認)
        sub_categories_data = []
        maker_slug = request.query_params.get('maker') # makerフィルタのパラメーターを取得
        
        # makerフィルタがある場合のみ集計を実行
        if maker_slug:
            # 2-1. final_category ごとの商品件数を集計
            category_counts = queryset.values('final_category').annotate(
                count=Count('final_category')
            ).order_by('-count')
            
            # 2-2. カテゴリIDのリストを抽出し、PrimaryCategoryから詳細情報を取得
            category_ids = [item['final_category'] for item in category_counts]
            
            # PrimaryCategoryからIDと完全なカテゴリ名を取得
            categories = PrimaryCategory.objects.filter(id__in=category_ids).values('id', 'name')
            
            # 2-3. カテゴリ名の整形とマップ作成
            category_map = {}
            for cat in categories:
                full_name = cat['name']
                # '~~' で分割し、最後の要素（最下層のカテゴリ名）を取得
                display_name = full_name.split('~~')[-1]
                category_map[cat['id']] = {
                    'id': cat['id'],
                    'name': display_name,         # 整形された表示名
                    'full_name': full_name         # フィルタリングに必要な完全名
                }
            
            # 2-4. 集計データとカテゴリ情報を結合
            for item in category_counts:
                cat_detail = category_map.get(item['final_category'])
                if cat_detail:
                    sub_categories_data.append({
                        'id': cat_detail['id'],
                        'name': cat_detail['name'],           # 整形された表示名
                        'full_name': cat_detail['full_name'], # フィルタリングに必要な完全名
                        'count': item['count'],
                    })

        # 3. ページネーションの適用 (既存のDRFのロジック)
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            response = self.get_paginated_response(serializer.data)
        else:
            serializer = self.get_serializer(queryset, many=True)
            response = Response(serializer.data)

        # 4. カテゴリ集計データをレスポンスのトップレベルに追加 (makerフィルタがある場合のみ)
        if sub_categories_data:
            response.data['sub_categories'] = sub_categories_data
            
        return response


# ==============================================================================
# CategoryListView (階層型カテゴリ一覧API)
# ==============================================================================
class CategoryListView(generics.ListAPIView):
    """
    トップレベル（親を持たない）カテゴリを取得し、
    再帰的に全ての子カテゴリを含むリストを返す
    """
    serializer_class = CategorySerializer

    def get_queryset(self):
        # parent が null の PrimaryCategory (ルート/トップレベルカテゴリ) のみを取得
        return PrimaryCategory.objects.filter(parent__isnull=True).order_by('id')