# core/views.py
from rest_framework import viewsets
from .models import Item
from .serializers import ItemSerializer
from django.views.generic import ListView
from .pagination import StandardResultsPagination # ★ 追記: ページネーションクラスをインポート

class ItemViewSet(viewsets.ModelViewSet):  # ★ このクラス名が重要
    # 公開フラグがTrueのアイテムのみを取得
    # queryset = Item.objects.filter(is_published=True).order_by('id')
    #queryset = Item.objects.all().order_by('id')
    
    # ★★★ 追記: ページネーションクラスを適用 ★★★
    pagination_class = StandardResultsPagination
    
    # 公開フラグがTrueのアイテムのみを取得
    queryset = Item.objects.filter(is_published=True).order_by('id')

    #serializer_class = ItemSerializer
    serializer_class = ItemSerializer
# ★ 以下の ItemListView クラスをファイルに追加 ★
class ItemListView(ListView):
    # 使用するモデルを指定
    model = Item 
    
    # 使用するテンプレートファイル名を指定
    template_name = 'item_list.html' 
    
    # 1ページに表示するアイテム数を指定 (オプション)
    paginate_by = 30 
    
    # クエリセットをカスタマイズして、公開されているアイテムを降順で取得
    def get_queryset(self):
        return Item.objects.filter(is_published=True).order_by('-release_date')