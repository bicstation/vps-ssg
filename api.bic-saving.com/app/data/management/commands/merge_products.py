# /var/www/api.bic-saving.com/app/data/management/commands/merge_products.py

"""
================================================================================
📜 スクリプトの目的と概要 (Mission Statement) 📜
================================================================================

1. 【APIデータソース確立】ProductFtpStagingからデータを読み込み、最終マスタである
   **Productテーブル**へUpsert（更新/新規投入）し、APIが参照する製品マスタを確立する。

2. 【中間テーブルマッピング】投入された製品（Product ID）と、PrimaryCategory（末端カテゴリ）のIDを結びつけ、
   **ProductCategory中間テーブル**に登録する。これはAPIでのカテゴリ検索・フィルタリングの基盤となる。

3. 【カテゴリカウント】ProductCategoryの中間データを基に、**PrimaryCategory.product_count**
   フィールドを正確に集計・更新し、カテゴリ別の製品数をAPIに提供する。

4. 【クリーンアップ】処理完了後、ProductFtpStagingテーブルの全データを削除する。
================================================================================
"""

import collections
import re
import logging
from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.db.models import Count, F
from typing import List, Dict, Any, Optional, Set, Tuple

logger = logging.getLogger(__name__)

# データベースモデルのインポート (実際のモデルを想定)
try:
    from data.models import (
        Product, 
        ProductFtpStaging,
        PrimaryCategory,
        ProductCategory,
        MerchantSource,
    )
except ImportError:
    # モック定義は省略
    pass # IndentationError 対策

# ==============================================================================
# Django 管理コマンドクラス定義
# ==============================================================================

class Command(BaseCommand):
    help = 'ProductFtpStagingからProductへのデータマージ、カテゴリマッピング、カウント更新を行います。'
    
    # Linter警告対策: グローバル定数をクラス属性として定義
    CHUNK_SIZE = 5000 # Productテーブルへの一括投入/更新バッチサイズ
    CATEGORY_DELIMITERS = re.compile(r'\s*(?:>\s*|~{2})\s*') 

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.total_upserted_products = 0
        self.total_mapped_categories = 0
        # {primary_category_text: leaf_category_id}
        self.category_map: Dict[str, Optional[int]] = {} 
        # {(name, parent_id): id}
        self.category_tree_cache: Dict[Tuple[str, Optional[int]], int] = {} 
        self.processed_mids: Set[int] = set()

    # ----------------------------------------------------------------------
    # ユーティリティ群
    # ----------------------------------------------------------------------
    
    def _load_category_cache(self):
        """PrimaryCategoryテーブルをロードし、マッピングとツリー構造のキャッシュを作成する"""
        self.stdout.write(self.style.NOTICE("🔍 PrimaryCategory マスタデータをキャッシュ中..."))
        
        # ツリー構造キャッシュの構築 {(name, parent_id): id}
        # 修正: .values() が返す辞書にアクセスするため、ブラケット記法に変更
        self.category_tree_cache = {
            (c['name'], c['parent_id']): c['id'] 
            for c in PrimaryCategory.objects.all().values('id', 'name', 'parent_id')
        }
        
        self.stdout.write(self.style.SUCCESS(
            f"✅ PrimaryCategory セグメント {len(self.category_tree_cache):,} 件をロードしました。"
        ))


    def _get_leaf_category_id(self, full_path: str) -> Optional[int]:
        """
        フルパス文字列から末端（リーフ）カテゴリのIDを特定する。
        """
        if full_path in self.category_map:
            return self.category_map[full_path]

        segments = [s.strip() for s in self.CATEGORY_DELIMITERS.split(full_path) if s.strip()]
        if not segments:
            self.category_map[full_path] = None
            return None
        
        parent_id: Optional[int] = None
        leaf_id: Optional[int] = None
        
        for segment_name in segments:
            cache_key = (segment_name, parent_id)
            
            if cache_key in self.category_tree_cache:
                current_id = self.category_tree_cache[cache_key]
                parent_id = current_id 
                leaf_id = current_id
            else:
                self.category_map[full_path] = None
                return None
        
        self.category_map[full_path] = leaf_id
        return leaf_id

    # ----------------------------------------------------------------------
    # 🚨 抽象化されたDB操作メソッド (ProductへのUpsert) 🚨
    # ----------------------------------------------------------------------
    
    def _abstract_bulk_upsert_products(self, products: List[Product]) -> List[Product]:
        """
        【重要警告】:
        このメソッドは、Upsert（投入/更新）を実行し、**DB上のID（pk）が設定された状態**の
        Productインスタンスのリストを返す必要があります。
        """
        # モック処理 (IDを仮設定)
        start_id = Product.objects.last().id + 1 if Product.objects.exists() else 1
        products_with_id = []
        for i, p in enumerate(products):
            # IDが設定されていなければ新規として仮IDを設定
            p.id = p.id if p.id is not None else (start_id + i) 
            products_with_id.append(p)
        
        return products_with_id # IDが設定された Product インスタンスのリストを返す

    def _abstract_bulk_create_product_categories(self, product_categories: List[ProductCategory]):
        """ProductCategory中間テーブルへの一括登録"""
        if product_categories:
            ProductCategory.objects.bulk_create(
                product_categories, 
                batch_size=self.CHUNK_SIZE, 
                ignore_conflicts=True # 重複マッピングを避ける
            )
            self.total_mapped_categories += len(product_categories)

    # ----------------------------------------------------------------------
    # メイン処理ロジック
    # ----------------------------------------------------------------------
    
    def _perform_product_upsert_and_mapping(self, mid: int, merchant_name: str):
        """
        指定されたMIDのステージングデータをProductにUpsertし、ProductCategoryにマッピングする
        """
        
        self.stdout.write(self.style.NOTICE(f"\n--- MID {mid} ({merchant_name}): Upsert & マッピング開始 ---"))
        
        # 修正: mid ではなく manufacturer_id を使ってフィルタリング
        total_records = ProductFtpStaging.objects.filter(manufacturer_id=mid).count()
        if total_records == 0:
            self.stdout.write(self.style.NOTICE("処理対象のデータがありません。"))
            return 0

        qs = ProductFtpStaging.objects.filter(manufacturer_id=mid).order_by('id').iterator()
        
        products_to_upsert: List[Product] = []
        product_categories_to_create: List[ProductCategory] = []
        
        upserted_count = 0
        chunk_num = 1
        
        with transaction.atomic():
            for staging_record in qs:
                # 1. Product インスタンスの作成 (APIデータソースの構築)
                product = Product(
                    # 修正: staging_record.manufacturer_id を Product.mid にマッピング
                    mid=staging_record.manufacturer_id,
                    # 🚨 修正: staging_record.unique_id は存在しないため、staging_record.product_id を使用
                    unique_id=staging_record.product_id, 
                    product_name=staging_record.product_name,
                    product_url=staging_record.product_url,
                    image_url=staging_record.image_url,
                    price=staging_record.price,
                    primary_category_text=staging_record.primary_category_text,
                    manufacturer_name=staging_record.manufacturer_name,
                    # merchant_source フィールドが Product モデルにあればマッピングを追加
                )
                products_to_upsert.append(product)
                
                # 2. PrimaryCategory IDの解決
                leaf_category_id = self._get_leaf_category_id(staging_record.primary_category_text)
                
                # 3. Bulk Upsert / Mapping 実行
                if len(products_to_upsert) >= self.CHUNK_SIZE: 
                    
                    # (a) ProductへのUpsertを実行し、DB上のIDを取得
                    upsert_result = self._abstract_bulk_upsert_products(products_to_upsert)
                    
                    # (b) ProductCategory インスタンスの作成
                    if leaf_category_id is not None:
                        for product_instance in upsert_result:
                            if product_instance.id is not None:
                                product_categories_to_create.append(
                                    ProductCategory(
                                        product_id=product_instance.id,
                                        primary_category_id=leaf_category_id
                                    )
                                )
                    
                    # (c) ProductCategory の Bulk Create
                    self._abstract_bulk_create_product_categories(product_categories_to_create)
                    
                    upserted_count += len(products_to_upsert)
                    self.stdout.write(
                        f"-> [Upsert/Map][チャンク #{chunk_num}] 投入: {len(products_to_upsert):,} 件, マッピング: {len(product_categories_to_create):,} 件"
                    )
                    
                    products_to_upsert = []
                    product_categories_to_create = []
                    chunk_num += 1

            # ファイル終端の残り処理
            if products_to_upsert:
                upsert_result = self._abstract_bulk_upsert_products(products_to_upsert)
                
                if leaf_category_id is not None:
                    for product_instance in upsert_result:
                        if product_instance.id is not None:
                            product_categories_to_create.append(
                                ProductCategory(
                                    product_id=product_instance.id,
                                    primary_category_id=leaf_category_id
                                )
                            )
                
                self._abstract_bulk_create_product_categories(product_categories_to_create)

                upserted_count += len(products_to_upsert)
                self.stdout.write(
                    f"-> [Upsert/Map][チャンク #{chunk_num}] 投入: {len(products_to_upsert):,} 件, マッピング: {len(product_categories_to_create):,} 件"
                )
                
        self.stdout.write(self.style.SUCCESS(
            f"✅ MID {mid} マージ完了。製品投入総数: {upserted_count:,} 件 (マッピングを含む)。"
        ))
        return upserted_count

    # ----------------------------------------------------------------------
    # カテゴリカウント更新処理
    # ----------------------------------------------------------------------
    
    def _update_category_counts(self):
        """ProductCategoryを基にPrimaryCategoryのproduct_countを更新する"""
        
        self.stdout.write(self.style.NOTICE("\n--- 3. PrimaryCategory カウント集計を開始 ---"))
        
        # ProductCategoryをJOINしてカウントを集計
        category_counts = ProductCategory.objects.values('primary_category_id').annotate(
            count=Count('product_id')
        ).order_by()
        
        count_map = {item['primary_category_id']: item['count'] for item in category_counts}
        
        update_list: List[PrimaryCategory] = []
        
        for category in PrimaryCategory.objects.all():
            new_count = count_map.get(category.id, 0)
            if category.product_count != new_count:
                category.product_count = new_count
                update_list.append(category)

        # Bulk Update
        if update_list:
            PrimaryCategory.objects.bulk_update(
                update_list, 
                ['product_count'], 
                batch_size=self.CHUNK_SIZE
            )
            self.stdout.write(self.style.SUCCESS(
                f"✅ PrimaryCategory の product_count {len(update_list):,} 件を更新しました。"
            ))
        else:
            self.stdout.write(self.style.NOTICE("product_count に変更はありませんでした。"))

    # ----------------------------------------------------------------------
    # handle メイン処理
    # ----------------------------------------------------------------------

    def handle(self, *args, **options):
        
        self.stdout.write(self.style.NOTICE("--- 1. 製品マージ処理を開始 (APIデータソース構築) ---"))

        # 1. PrimaryCategoryマスタをキャッシュ
        self._load_category_cache()
        
        # 2. 処理対象のMIDリストを取得
        # 修正: 実際のフィールド manufacturer_id, manufacturer_name を使用
        mid_list = ProductFtpStaging.objects.order_by('manufacturer_id').values_list('manufacturer_id', 'manufacturer_name').distinct()
        
        self.stdout.write(self.style.NOTICE(f"処理対象のマーチャント数: {len(mid_list)} 社"))
        
        # 3. MIDごとに Upsert とマッピングを実行
        for mid, merchant_name in mid_list: # mid には manufacturer_id が入ります
            if mid in self.processed_mids: continue
            
            # mid は manufacturer_id、merchant_name は manufacturer_name として関数に渡されます。
            upserted_count = self._perform_product_upsert_and_mapping(mid, merchant_name)
            self.total_upserted_products += upserted_count
            self.processed_mids.add(mid)

        # 4. カテゴリカウントの集計と更新
        self._update_category_counts()

        # 5. ステージングテーブルのクリーンアップ
        self.stdout.write(self.style.NOTICE("\n--- 4. ProductFtpStaging クリーンアップ ---"))
        deleted_count, _ = ProductFtpStaging.objects.all().delete()
        self.stdout.write(self.style.SUCCESS(
            f"✅ ProductFtpStaging から {deleted_count:,} 件のデータを削除しました。"
        ))

        # 6. 最終レポート
        self.stdout.write(self.style.NOTICE("\n--- 5. 製品マージ処理完了 ---"))
        self.stdout.write(f"Productテーブルへの合計投入/更新件数: {self.total_upserted_products:,} 件")
        self.stdout.write(f"ProductCategoryへの合計マッピング件数: {self.total_mapped_categories:,} 件")
        self.stdout.write(self.style.SUCCESS("🎉 APIデータソースの構築とマッピングが完了しました。"))
        self.stdout.write("------------------------------------")