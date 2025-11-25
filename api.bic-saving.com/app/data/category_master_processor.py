import collections
from typing import Dict, List, Any, Optional
from django.db import transaction
from django.db.models import F
# 💡 実際のmodels.pyのパスに合わせてインポートを調整してください
from data.models import PrimaryCategory, ProductCategory 
from django.core.management.base import BaseCommand 

CHUNK_SIZE = 5000 # FTPコマンドと共通のバルク処理サイズ

# FTP/APIコマンドで使用されるNamedTupleの定義
ProductData = collections.namedtuple(
    "ProductData", 
    [
        "product_id", "name", "sku", "manufacturer_name", "price", "sale_price", 
        "description", "short_description", "product_url", "image_url",
        "primary_category_text",  # 末端カテゴリ名 (子)
        "secondary_category_text", # 親カテゴリ名
        "mid", "product_instance" # Productインスタンス
    ]
)

class CategoryMasterProcessor:
    """
    複数のデータソースからのカテゴリ情報を収集し、統合してDBにカテゴリ階層を構築するクラス。
    キャッシュは静的変数として定義し、異なるコマンドインスタンス間で共有されます。
    """
    
    # 複数のインポートコマンド間で共有される静的キャッシュ
    # key: 末端カテゴリ名 (子), value: 親カテゴリ名 (空文字列もあり)
    primary_category_cache: Dict[str, str] = {}
    # 全てのProductData (商品情報とProductインスタンス) のリスト
    product_data_cache: List[Any] = [] 

    @classmethod
    def reset_caches(cls):
        """処理開始前にキャッシュを初期化します。"""
        cls.primary_category_cache.clear()
        cls.product_data_cache.clear()
        # 💡 ここで念のため、PrimaryCategoryとProductCategoryのリレーションを削除する場合は、
        # 💡 マスタートランザクション内で実行する必要があります。

    @classmethod
    def build_categories_and_relations(cls, stdout: Any, style: Any):
        """
        キャッシュされた全カテゴリ情報と商品データを基に、カテゴリのDB構築とリレーション作成を一度に実行する。
        """
        if not cls.primary_category_cache:
            stdout.write(style.WARNING("\n⚠️ 投入データがないため、カテゴリ処理をスキップします。"))
            return

        stdout.write(style.NOTICE("\n--- 5. カテゴリ階層の統合構築とリレーション作成を開始 ---"))
        
        # 1. カテゴリ階層の決定とDBへのUPSERT
        
        category_upsert_list: List[PrimaryCategory] = []
        category_name_to_parent_name: Dict[str, str] = cls.primary_category_cache
        
        # 既存のカテゴリデータをロードし、IDと名前のマップを作成
        existing_categories: Dict[str, PrimaryCategory] = {
            c.name: c for c in PrimaryCategory.objects.all()
        }
        
        # 新しいカテゴリのPrimaryCategoryインスタンスを作成
        # 処理中に存在しない親カテゴリもDBに投入されうるため、親オブジェクトの存在チェックは必須
        
        # まず、親カテゴリとなるもの（parent_name）も含めて、未登録のカテゴリを全て新規作成対象とする
        all_unique_names = set(category_name_to_parent_name.keys())
        
        # 新規作成リスト
        new_cats_to_create: Dict[str, PrimaryCategory] = {}
        # 親ID更新リスト (既存のカテゴリで親IDが変わったもの)
        update_cats: List[PrimaryCategory] = []

        # 1. 新規カテゴリの特定とインスタンス作成
        for name in all_unique_names:
            if name and name not in existing_categories and name not in new_cats_to_create:
                # 暫定的な新規インスタンスを作成 (parentは後で設定)
                new_cats_to_create[name] = PrimaryCategory(name=name)
        
        # 2. 新規カテゴリのバルクインサート
        if new_cats_to_create:
             with transaction.atomic():
                PrimaryCategory.objects.bulk_create(list(new_cats_to_create.values()))
                stdout.write(style.SUCCESS(f"-> PrimaryCategory 新規作成: {len(new_cats_to_create):,} 件"))

        # 3. DBから最新のカテゴリマップを再ロード (IDと親の確定のため)
        final_category_map: Dict[str, PrimaryCategory] = {
            c.name: c for c in PrimaryCategory.objects.all()
        }

        # 4. 親IDの更新処理
        for category_name, parent_name in category_name_to_parent_name.items():
            if not category_name or category_name not in final_category_map:
                continue

            current_cat_obj = final_category_map[category_name]
            
            # 親カテゴリのオブジェクトを決定
            parent_obj = final_category_map.get(parent_name) if parent_name else None
            
            # 親カテゴリのIDを取得 (Noneの場合はNone)
            target_parent_id = parent_obj.id if parent_obj else None
            current_parent_id = current_cat_obj.parent_id
            
            if current_parent_id != target_parent_id:
                # 親IDが変更されている場合、更新リストに追加
                current_cat_obj.parent = parent_obj
                update_cats.append(current_cat_obj)
        
        # 5. 親IDのバルクアップデート
        if update_cats:
            with transaction.atomic():
                PrimaryCategory.objects.bulk_update(update_cats, ['parent'])
                stdout.write(style.SUCCESS(f"-> PrimaryCategory 親ID更新: {len(update_cats):,} 件"))


        # 6. リレーションテーブル (ProductCategory) のクリーンアップと再作成
        
        # 全商品に紐づく既存リレーションを一括削除
        # 💡 ProductとPrimaryCategoryもtruncate-all以外で削除する場合はこの位置に移動が必要
        with transaction.atomic():
            ProductCategory.objects.all().delete()
            stdout.write("-> ProductCategory テーブルをクリーンアップしました。")
        
        # 7. 商品とカテゴリのリレーションをバルク作成
        relations_to_create: List[ProductCategory] = []
        relation_count = 0
        
        final_category_id_map: Dict[str, int] = {k: v.id for k, v in final_category_map.items()}

        for pdata in cls.product_data_cache:
            product_obj = pdata.product_instance
            category_name = pdata.primary_category_text

            if category_name and category_name in final_category_id_map:
                category_id = final_category_id_map[category_name]
                
                # Product.id (product_obj.pk) はバルクアップデート後に確定しているため利用可能
                relations_to_create.append(
                    ProductCategory(
                        product_id=product_obj.pk,
                        category_id=category_id
                    )
                )
                relation_count += 1
                
            if len(relations_to_create) >= CHUNK_SIZE: 
                 ProductCategory.objects.bulk_create(relations_to_create)
                 relations_to_create.clear()
                 
        if relations_to_create:
            ProductCategory.objects.bulk_create(relations_to_create)

        stdout.write(style.SUCCESS(f"✅ ProductCategory リレーション作成完了: {relation_count:,} 件"))
        stdout.write(style.NOTICE("--- カテゴリ統合構築完了 ---"))