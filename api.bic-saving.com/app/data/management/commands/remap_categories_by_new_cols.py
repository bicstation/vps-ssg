# /var/www/api.bic-saving.com/app/data/management/commands/remap_categories_by_new_cols.py

# ==============================================================================
# 📄 スクリプト説明: Product カテゴリID再マッピング (Final Category接続)
# ==============================================================================
# 目的: 
#   Productテーブルの新しい外部キーフィールド 'final_category_id' (PrimaryCategoryへのFK) 
#   に対して、Productの既存のテキストフィールド ('main_category_name' と 
#   'sub_category_text') を利用して、完成したPrimaryCategoryツリーのIDを接続する。
# 
# 前提:
#   1. PrimaryCategoryテーブルのツリー構造は、既にFTPデータで完成していること。
#   2. Productモデルに新しいForeignKeyフィールド 'final_category' (DBカラム名: final_category_id) が
#      マイグレーションによって追加済みであること。
# 
# 処理概要:
#   1. PrimaryCategoryの全ツリーをキャッシュする。
#   2. Productデータをチャンク単位で取得し、'main_category_name'と'sub_category_text'を結合し、カテゴリパスを再構築する。
#   3. 再構築したパスをキャッシュされたツリーで下へ辿り、末端のカテゴリID (found_final_id) を特定する。
#   4. 見つかったIDで Product.final_category_id を一括更新 (bulk_update) する。
#   5. パスが見つからない場合は、見つかった最も深い親カテゴリのIDで更新を停止し、Productをその親に接続する。
# ==============================================================================

import re
from typing import Dict, Optional, Tuple
from django.core.management.base import BaseCommand
from django.db import transaction

# 💡 モデルのインポート名を確認してください
from data.models import PrimaryCategory, Product 

# --- 定数 ---
CHUNK_SIZE = 1000
PathTuple = Tuple[str, ...]
CategoryCacheKey = Tuple[str, Optional[int]]

class Command(BaseCommand):
    help = 'Productの main_category_name と sub_category_text に基づいて final_category_id を更新する'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # (name, parent_id) -> category_id のマッピングを保持 (PrimaryCategoryの確定ツリー)
        self.category_cache: Dict[CategoryCacheKey, int] = {}
        
    def _parse_category_path(self, path_text: str) -> Optional[PathTuple]:
        """ 'A>B>C' 形式のパスをタプル ('A', 'B', 'C') にパースする """
        if not path_text:
            return None
        # 区切り文字: 半角 `>`、半角チルダ `~`、全角チルダ `～`
        segments = re.split(r'[>~～]', path_text) 
        segments = [s.strip() for s in segments if s.strip()]
        
        return tuple(segments) if segments else None
    
    def _load_category_cache(self):
        """ 既存の PrimaryCategory データをキャッシュする """
        self.stdout.write("🔍 既存の PrimaryCategory ツリーをキャッシュ中...")
        existing_categories = PrimaryCategory.objects.all().values('id', 'name', 'parent_id')
        
        for category in existing_categories:
            key: CategoryCacheKey = (category['name'], category['parent_id'])
            self.category_cache[key] = category['id']
            
        self.stdout.write(f"✅ PrimaryCategory {len(self.category_cache):,} 件をキャッシュしました。")


    def handle(self, *args, **options):
        self.stdout.write("--- 1. Product カテゴリID再マッピング処理を開始 ---")

        # 1. PrimaryCategory ツリーをキャッシュ
        self._load_category_cache()
        if not self.category_cache:
             self.stderr.write(self.style.ERROR("❌ PrimaryCategory が空です。先にツリーを完成させてください。"))
             return

        # 2. Product データの準備 (main_category_nameが空でないものを対象)
        products_to_remap = Product.objects.filter(
            main_category_name__isnull=False
        ).exclude(
            main_category_name=''
        ).values('id', 'main_category_name', 'sub_category_text')

        total_products = products_to_remap.count()
        self.stdout.write(f"再マッピング対象の Product 総件数: {total_products:,} 件")
        
        updated_products = []
        updates_count = 0
        
        self.stdout.write("--- 2. カテゴリパスの再構築とID検索 ---")
        
        # 3. 再構築とID検索
        for product in products_to_remap.iterator(chunk_size=CHUNK_SIZE):
            product_id = product['id']
            main_name = product['main_category_name'].strip()
            sub_text = product['sub_category_text'] if product['sub_category_text'] else ''
            
            # 完全なパスを構築
            full_path_text = f"{main_name}>{sub_text}"
            
            # パスをタプルに分解
            parsed_path = self._parse_category_path(full_path_text)
            if not parsed_path:
                continue

            current_parent_id: Optional[int] = None
            found_final_id: Optional[int] = None

            # パスを辿って末端IDを探索
            for segment_name in parsed_path:
                key: CategoryCacheKey = (segment_name, current_parent_id)
                
                # キャッシュから確定 ID を取得
                category_id = self.category_cache.get(key)
                
                if category_id is None:
                    # 確定ツリーにパスが存在しない場合、探索を停止（警告ログ出力は停止済み）
                    break 
                
                found_final_id = category_id
                current_parent_id = category_id
            
            
            # 4. 更新リストへの追加
            if found_final_id is not None:
                # Productインスタンスを作成
                product_obj = Product(
                    id=product_id 
                )
                # ターゲットは新フィールド final_category の ID
                product_obj.final_category_id = found_final_id 
                
                updated_products.append(product_obj)
                updates_count += 1
                
                if len(updated_products) >= CHUNK_SIZE:
                    # 一括更新実行
                    self._perform_bulk_update(updated_products)
                    updated_products = [] # リストをクリア

        # 5. 残りの更新を実行
        if updated_products:
            self._perform_bulk_update(updated_products)

        self.stdout.write(f"--- 3. 処理完了 ---")
        self.stdout.write(self.style.SUCCESS(
            f"✅ Product の final_category_id を {updates_count:,} 件、新しいカテゴリツリーに接続しました。"
        ))


    def _perform_bulk_update(self, products_list):
        """ Productテーブルの final_category_id の一括更新を実行する """
        try:
            with transaction.atomic():
                Product.objects.bulk_update(
                    products_list, 
                    # ターゲットフィールド名も final_category_id に修正
                    ['final_category_id'], 
                    batch_size=CHUNK_SIZE
                )
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ Product の ID 一括更新中にエラー: {e}"))
            # エラーが発生した場合はリストをクリアし、処理を続行
            products_list.clear()
            pass


    def _print_final_summary(self, product_count: int, updated_count: int):
        self.stdout.write("\n--- 4. Product カテゴリID再マッピング処理完了 ---")
        self.stdout.write(f"Product 総件数: {product_count:,} 件")
        self.stdout.write(f"final_category_id が更新された Product 数: {updated_count:,} 件")
        self.stdout.write("------------------------------------")