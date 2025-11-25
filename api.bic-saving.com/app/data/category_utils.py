import re
import collections
from typing import Dict, List, Any, Optional, NamedTuple, TYPE_CHECKING

# 循環参照エラーを避けるため、型ヒントにProductを使用
if TYPE_CHECKING:
    from data.models import Product 

# 階層の区切り文字を定義（処理関数内で使用）
PRIMARY_CATEGORY_SEPARATOR = r'>'      # 主カテゴリ内の区切り文字
SECONDARY_CATEGORY_SEPARATOR = r'~~'   # 副カテゴリ内の区切り文字


# 商品データ構造の定義 (NamedTupleを使用して、FTPとAPIで統一的に扱う)
# NamedTupleはProductDBオブジェクトの代わりにキャッシュに格納するデータ構造を定義します
# API/FTPコマンドが投入したProductオブジェクトを指す product_instance も含める
ProductData = NamedTuple(
    "ProductData", 
    [
        ("product_id", str), ("name", str), ("sku", str), ("manufacturer_name", Optional[str]), # 🔥 修正: manufacturer_nameの型はOptional[str]
        ("price", Optional[float]), ("sale_price", Optional[float]), ("description", Optional[str]), 
        ("short_description", Optional[str]), ("product_url", str), ("image_url", str),
        ("primary_category_text", Optional[str]),    # オリジナル主カテゴリテキスト
        ("secondary_category_text", Optional[str]),  # オリジナル副カテゴリテキスト
        ("main_category_name", Optional[str]),       # 抽出された主カテゴリのトップレベル名
        ("mid", str), 
        ("product_instance", 'Product') # DB投入済みのProductインスタンス
    ]
)


class CategoryMasterProcessor:
    """
    複数のデータソースからのカテゴリ情報を収集し、統合するための静的キャッシュクラス。
    すべてのインポートコマンド間で共有され、マスターコマンドがカテゴリ構築に利用します。
    """
    
    # 静的キャッシュ 1: カテゴリ階層情報
    # key: 末端カテゴリ名 (子), value: 親カテゴリ名 (空文字列もあり)
    # FTP/APIの両データソースの全カテゴリ階層をここに集約する
    primary_category_cache: Dict[str, str] = {}
    
    # 静的キャッシュ 2: 全ての商品データとDB投入済みProductインスタンス
    # カテゴリリレーションを作成するために必要
    product_data_cache: List[ProductData] = [] 

    @classmethod
    def reset_caches(cls):
        """マスターコマンドの処理開始前にキャッシュを初期化します。"""
        cls.primary_category_cache.clear()
        cls.product_data_cache.clear()
        
    @staticmethod
    def _clean_category_name(name: str) -> str:
        """カテゴリ名をクリーンアップする共通処理。"""
        if not name:
            return ""
        cleaned_name = name.strip()
        cleaned_name = cleaned_name.replace('　', ' ').strip() 
        cleaned_name = ' '.join(cleaned_name.split()) 
        return cleaned_name


# ✅ 外部から呼び出されるカテゴリ処理関数 (キャッシュへの投入のみを行う)
def process_categories_for_product(
    primary_category_text: Optional[str], 
    secondary_category_text: Optional[str],
    manufacturer_name: Optional[str], # 🔥 修正: manufacturer_nameを引数に追加
    product_instance: 'Product' # DBに投入済みのProductインスタンス
) -> None:
    """
    DBに商品が投入された後、カテゴリ情報とProductインスタンスを共通キャッシュに格納する。
    ここではDB操作（PrimaryCategoryやProductCategoryのget_or_create）は行わない。
    """
    
    # 1. カテゴリテキストの抽出とクリーンアップ
    
    # 主カテゴリパーツを取得 ('>'で分割)
    primary_parts = [
        CategoryMasterProcessor._clean_category_name(part)
        for part in re.split(PRIMARY_CATEGORY_SEPARATOR, primary_category_text or "") 
        if CategoryMasterProcessor._clean_category_name(part)
    ]
    # 副カテゴリパーツを取得 ('~~'で分割)
    secondary_parts = [
        CategoryMasterProcessor._clean_category_name(part)
        for part in re.split(SECONDARY_CATEGORY_SEPARATOR, secondary_category_text or "") 
        if CategoryMasterProcessor._clean_category_name(part)
    ]
    
    # 主カテゴリのトップレベル名を抽出する (FTP接続と同様の処理)
    extracted_main_category_name: Optional[str] = primary_parts[0] if primary_parts else None

    # 2. カテゴリ階層情報をキャッシュに登録
    all_category_parts = primary_parts + secondary_parts

    # 統合された階層を上から順に処理し、{子: 親} のペアをキャッシュする
    for i, child_name in enumerate(all_category_parts):
        
        # 親の名前を決定 (前の要素が親)
        parent_name = all_category_parts[i-1] if i > 0 else ''
        
        # primary_category_cache: {子カテゴリ名: 親カテゴリ名}
        # すでにキャッシュされていても上書きでOK (異なるインポート元で同じ階層がある場合)
        if child_name not in CategoryMasterProcessor.primary_category_cache:
             CategoryMasterProcessor.primary_category_cache[child_name] = parent_name
        
    
    # 3. 商品データとProductインスタンスをキャッシュ
    # ProductData NamedTupleにAPIデータから取得できる情報のみを格納
    CategoryMasterProcessor.product_data_cache.append(
        ProductData(
            product_id=product_instance.product_id,
            name=product_instance.product_name,
            sku=product_instance.sku,
            manufacturer_name=manufacturer_name, # 🔥 修正: 渡されたmanufacturer_nameを格納
            price=product_instance.price, 
            sale_price=None,        
            description=None,       
            short_description=None, 
            product_url=product_instance.product_url, 
            image_url=product_instance.image_url,
            # オリジナルのカテゴリテキストもキャッシュに残しておく
            primary_category_text=primary_category_text,
            secondary_category_text=secondary_category_text,
            # 抽出したトップレベルカテゴリ名を格納
            main_category_name=extracted_main_category_name, 
            mid=product_instance.manufacturer_id, 
            product_instance=product_instance, # DB投入済みのProductインスタンス
        )
    )