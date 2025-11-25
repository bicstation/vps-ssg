# core/urls.py

from django.urls import path
# ItemListViewを正しくインポート
from .views import ItemListView 

urlpatterns = [
    # このファイルが config/urls.py からルートパス ('/') にインクルードされるため、
    # ここでも空パス ('') に ItemListView を割り当てる
    path('', ItemListView.as_view(), name='item_list'), 
]