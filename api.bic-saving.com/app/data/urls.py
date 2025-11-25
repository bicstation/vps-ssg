# /var/www/api.bic-saving.com/app/data/urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProductViewSet, MakerViewSet, CategoryListView, MIDResolveView 

# ==============================================================================
# 1. DefaultRouter による ViewSet のルーティング
# ==============================================================================
router = DefaultRouter()
router.register(r'products', ProductViewSet, basename='product')
router.register(r'makers', MakerViewSet, basename='maker') 

# ==============================================================================
# 2. path() による汎用 View のルーティング
# ==============================================================================
urlpatterns = [
    # 1. カテゴリ一覧
    path('categories/', CategoryListView.as_view(), name='category-list'),
    
    # 2. MID解決API (新しいパス)
    # これが正しくルーターの前に来るように定義する
    path('affiliate/mid-resolve/', MIDResolveView.as_view(), name='mid-resolve'),
    
    # 3. ルーターで定義されたURLを最後にインクルードする (ワイルドカードが他のパスをブロックしないように)
    path('', include(router.urls)), 
]