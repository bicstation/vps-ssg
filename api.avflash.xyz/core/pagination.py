# core/pagination.py

from rest_framework.pagination import PageNumberPagination

class StandardResultsPagination(PageNumberPagination):
    # settings.py の 'PAGE_SIZE' (20) がデフォルトとして適用されますが、
    # ここで明示的に上書きすることも可能です。
    page_size = 20 
    
    # クライアントが page_size を変更できるようにするオプション (例: ?page_size=50)
    page_size_query_param = 'page_size' 
    
    # クライアントが指定できるページサイズの上限
    max_page_size = 100