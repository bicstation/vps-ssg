# /var/www/api.bic-saving.com/app/data/management/commands/normalize_categories.py

"""
カテゴリツリー構築と正規化のためのコマンド。
主なロジックの変更点 (v17):

1. **パースロジックの修正 (V16)**: 
   - `_parse_category_path` を `[>~～]` に修正し、全ての区切り文字に対応。
2. **外部キー制約対応 (V17)**:
   - `_finalize_hierarchy` 内で、**削除対象となるカテゴリを親に持つ子カテゴリ**を特定し、
     削除前にその親IDを**正しい確定ID**、または**ルートノード (None)** に即時更新することで、
     コミット時の外部キー制約違反を回避します。
"""

import re
from typing import List, Optional, Dict, Tuple, Set
from collections import defaultdict

from django.core.management.base import BaseCommand
from django.db import connection, transaction 

# 💡 あなたのモデルのインポート名に合わせてください
from data.models import PrimaryCategory, Product 
# from your_app.models import PrimaryCategory, Product 

# --- 定数 ---
CHUNK_SIZE = 1000
CategoryCacheKey = Tuple[str, Optional[int]]
PathTuple = Tuple[str, ...]

class Command(BaseCommand):
    help = 'Productの category_path_text に基づいて PrimaryCategory ツリー構造を正規化し構築する'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # (name, parent_id) -> category_id のマッピングを保持 (常に最小IDを確定IDとして保持)
        self.category_cache: Dict[CategoryCacheKey, Optional[int]] = {}
        # 新規作成が必要なセグメントを保持
        self.new_segments_to_create: Dict[CategoryCacheKey, PrimaryCategory] = {}
    
    # --- 1. カテゴリツリー構築処理を開始 ---

    def handle(self, *args, **options):
        self.stdout.write("--- 1. カテゴリツリー構築処理を開始 ---")

        # 1. 既存カテゴリのキャッシュ (常に最小IDを確定IDとして採用)
        self._load_existing_category_cache()
        
        product_count = Product.objects.count()
        self.stdout.write(f"Productの総件数: {product_count:,} 件")
        
        # 2. ユニークなフルパスの抽出と新規セグメントの特定
        unique_paths_tuples = self._identify_new_segments()
        self.stdout.write(f"-> 処理されたユニークなフルパス件数: {len(unique_paths_tuples):,} 件")
        self.stdout.write(f"-> 新規作成が必要なカテゴリセグメント件数: {len(self.new_segments_to_create):,} 件")

        # 3. 新規 PrimaryCategory の一括投入と ID リカバリ
        if self.new_segments_to_create:
            self._perform_bulk_create_and_recover()
        else:
            self.stdout.write("新規に登録するカテゴリはありませんでした。")

        # 4. 階層構造の最終確定（Parent IDの更新と重複レコードの削除）
        updated_count = self._finalize_hierarchy(unique_paths_tuples)

        # 5. 処理結果の表示
        self._print_final_summary(product_count, updated_count)


    # --- 共通ユーティリティ ---
    
    def _parse_category_path(self, full_path_text: str) -> Optional[PathTuple]:
        """ 'A>B>C' 形式のパスをタプル ('A', 'B', 'C') にパースする """
        if not full_path_text:
            return None
        # 💥 V16 修正: 半角チルダ `~` に加えて 全角チルダ `～` も区切り文字に追加
        segments = re.split(r'[>~～]', full_path_text) 
        segments = [s.strip() for s in segments if s.strip()]
        
        return tuple(segments) if segments else None
    
    
    # --- 2. ユニークなフルパスの抽出と新規セグメントの特定 ---
    
    def _load_existing_category_cache(self):
        """ 既存のカテゴリデータをキャッシュする (重複は最小IDを採用) """
        self.stdout.write("🔍 既存の PrimaryCategory データをキャッシュ中 (ツリー構造)...")
        existing_categories = PrimaryCategory.objects.all().values('id', 'name', 'parent_id')
        
        # ⚠️ データの重複対応: (name, parent_id) が重複する場合、IDが最小のものを採用
        temp_cache: Dict[CategoryCacheKey, List[int]] = defaultdict(list)
        
        for category in existing_categories:
            key: CategoryCacheKey = (category['name'], category['parent_id'])
            temp_cache[key].append(category['id'])
            
        for key, ids in temp_cache.items():
            self.category_cache[key] = min(ids) # 最も小さい ID (最古の ID) を確定 ID とする
            
        self.stdout.write(f"✅ 既存カテゴリ {len(existing_categories):,} 件をキャッシュしました。")


    def _identify_new_segments(self) -> List[PathTuple]:
        """ Productからユニークなパスを抽出し、新規カテゴリセグメントを特定する """
        self.stdout.write("--- 2. ユニークなフルパスの抽出と新規セグメントの特定 ---")
        
        # ユニークなパスを Product.primary_category_text から取得
        unique_paths = Product.objects.order_by('primary_category_text').values_list(
            'primary_category_text', flat=True
        ).distinct()
        
        unique_paths_tuples: List[PathTuple] = []

        for full_text in unique_paths:
            parsed_path = self._parse_category_path(full_text)
            if not parsed_path:
                continue
            
            unique_paths_tuples.append(parsed_path)
            
            parent_id: Optional[int] = None
            
            for segment_name in parsed_path:
                key: CategoryCacheKey = (segment_name, parent_id)

                # 1. キャッシュに確定 ID があるかチェック (既存 or 既に新規登録予定)
                current_id = self.category_cache.get(key)
                if current_id is not None:
                    parent_id = current_id
                    continue
                
                # 2. 新規作成リストに存在するかチェック
                if key in self.new_segments_to_create:
                    break # 新規作成待ちなので、次のセグメントの親IDは確定できない

                # 3. 新規セグメントとして追加
                new_category = PrimaryCategory(
                    name=segment_name, 
                    parent_id=parent_id 
                )
                self.new_segments_to_create[key] = new_category
                
                # 新規作成予定のカテゴリをキャッシュに追加（IDは None で仮置き）
                self.category_cache[key] = None # 暫定的にNoneを入れ、次のセグメントにIDがないことを伝える
                
                break # 新規セグメントを見つけたら、このパスの探索は終了

        return unique_paths_tuples


    # --- 3. 新規 PrimaryCategory の一括投入と ID リカバリ ---
    
    def _perform_bulk_create_and_recover(self):
        """ 新規カテゴリを一括登録し、DBから ID を取得してキャッシュを更新する """
        self.stdout.write("--- 3. 新規 PrimaryCategory の一括投入とIDリカバリ ---")

        new_categories = list(self.new_segments_to_create.values())
        
        try:
            with transaction.atomic():
                PrimaryCategory.objects.bulk_create(new_categories, batch_size=CHUNK_SIZE)
                
            self.stdout.write(self.style.SUCCESS(
                f"✅ PrimaryCategory に {len(new_categories):,} 件を新規登録しました。"
            ))

            # 新規登録したカテゴリの ID を DB からリカバリし、キャッシュを更新する
            self._recover_new_ids()

        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ PrimaryCategory への新規一括登録中にエラー: {e}"))
            raise

    def _recover_new_ids(self):
        """ name, parent_id を使って DB から ID を取得し、キャッシュを更新する """
        
        # 新規登録されたカテゴリのキーリストを作成
        new_keys: List[CategoryCacheKey] = list(self.new_segments_to_create.keys())
        
        # DB から新規登録されたレコードを検索
        all_db_categories = PrimaryCategory.objects.filter(
            name__in=[k[0] for k in new_keys]
        ).values('id', 'name', 'parent_id').order_by('id') 
        
        recovered_ids: Dict[CategoryCacheKey, int] = {}
        
        # 💡 IDの重複を排除し、最小IDを確定値とする
        temp_recovered_ids: Dict[CategoryCacheKey, List[int]] = defaultdict(list)
        
        for cat in all_db_categories:
            key: CategoryCacheKey = (cat['name'], cat['parent_id'])
            if key in self.new_segments_to_create:
                temp_recovered_ids[key].append(cat['id'])
                
        for key, ids in temp_recovered_ids.items():
            recovered_ids[key] = min(ids) # 最小IDを確定値とする
        
        # 確定した ID でキャッシュを更新
        updated_count = 0
        for key, category_id in recovered_ids.items():
            # 既存のキャッシュを最小 ID で上書き
            self.category_cache[key] = category_id
            updated_count += 1
            
        self.stdout.write(self.style.SUCCESS(
            f"-> DBから {updated_count:,} 件のIDをリカバリし、キャッシュに追加しました。"
        ))


    # --- 4. 階層構造の最終確定（Parent IDの更新と重複レコードの削除） ---
    
    def _finalize_hierarchy(self, unique_paths_tuples):
        """
        全ユニークパス（パース済みタプル）を辿り、確定 ID を利用して、
        parent_id が古い値のままのカテゴリを一括更新し、重複レコードを削除する。
        """
        self.stdout.write("--- 4. 階層構造の最終確定（Parent IDの更新と重複レコードの削除） ---")
        
        # categories_to_update には PrimaryCategory オブジェクト (id, parent_id, name) を保持
        categories_to_update: List[PrimaryCategory] = []
        categories_to_delete: List[int] = [] # 💡 削除対象IDリスト
        # 削除・更新対象としてマークされた ID のセット
        updated_id_set: Set[int] = set() 

        # 1. DBから全レコードをID, name, parent_idの古い値で取得しマップ化
        all_categories_data = PrimaryCategory.objects.all().values('id', 'name', 'parent_id')
        category_by_id = {cat['id']: cat for cat in all_categories_data}
        
        # 2. 全てのカテゴリの確定キー (name, parent_id) -> ID のキャッシュ（最新かつ最小 ID）
        id_by_name_parent = self.category_cache 
        
        # 3. DB内の古いレコード情報から最終的な確定 ID リストを生成 (最小IDを採用)
        final_category_ids: Dict[CategoryCacheKey, int] = {}
        id_lists_by_key: Dict[CategoryCacheKey, List[int]] = defaultdict(list)
        for cat in all_categories_data:
            key: CategoryCacheKey = (cat['name'], cat['parent_id'])
            id_lists_by_key[key].append(cat['id'])
            
        for key, id_list in id_lists_by_key.items():
            final_category_ids[key] = min(id_list) if id_list else None
            
        
        for parsed_path in unique_paths_tuples:
            if not parsed_path: continue
            
            parent_id: Optional[int] = None # 確定した親ID
            
            for i, segment_name in enumerate(parsed_path):
                
                current_id: Optional[int] = None
                
                # A. 優先 1: 親IDが None の仮キーで検索 (未連結カテゴリの ID を取得するため)
                temp_cache_key: CategoryCacheKey = (segment_name, None)
                if i > 0 and temp_cache_key in id_by_name_parent: 
                    current_id = id_by_name_parent.get(temp_cache_key)

                # B. 優先 2: 見つからなかった場合、確定した親IDを持つキーで検索
                if current_id is None:
                    current_cache_key: CategoryCacheKey = (segment_name, parent_id)
                    current_id = id_by_name_parent.get(current_cache_key)
                    
                # C. 優先 3: 確定キーで見つからない場合、DB内の古いレコードから最小 ID を探す
                if current_id is None:
                    db_key: CategoryCacheKey = (segment_name, parent_id)
                    current_id = final_category_ids.get(db_key)


                if current_id is None:
                    # ⚠️ キャッシュミス対応: IDが見つからなくても処理をスキップ
                    self.stdout.write(self.style.WARNING(f"⚠️ 最終確定失敗: '{segment_name}' ({parent_id}) の ID がキャッシュにありません。パスをスキップします。"))
                    break 
                
                
                # 💡 重複カテゴリの削除判定 (現在のIDが確定IDより大きい/異なる場合)
                final_cache_key: CategoryCacheKey = (segment_name, parent_id)
                final_min_id = id_by_name_parent.get(final_cache_key)
                
                # final_min_id は、この確定キー (name, parent_id) の最小 ID
                if final_min_id is not None and current_id != final_min_id:
                    # current_id は、パスを辿って見つかった ID だが、最小 ID ではない（重複レコード）
                    
                    if current_id not in updated_id_set:
                        # これを削除対象とする
                        categories_to_delete.append(current_id)
                        updated_id_set.add(current_id) 
                        
                    # 親 ID を最小 ID に置き換えて次のループに進む (古い ID は使わず、正しい ID を使う)
                    parent_id = final_min_id
                    continue

                # --- 階層更新対象の決定 ---
                
                # i > 0 (子カテゴリ) で、まだ削除/更新対象に追加されていない場合
                if i > 0 and current_id not in updated_id_set: 
                    
                    # 3. DBに登録されている、この子カテゴリの情報を取得（DBの値は古い parent_id）
                    current_category_data = category_by_id.get(current_id)
                    
                    if current_category_data is not None:
                        current_db_parent_id = current_category_data['parent_id']
                        
                        # 4. DBの値（古い値）が確定値（新しい親 ID）と異なるかチェック
                        if current_db_parent_id != parent_id:
                            
                            # 更新対象に追加
                            update_obj = PrimaryCategory(
                                id=current_id, 
                                parent_id=parent_id # 確定した親ID
                            )
                            # 💥 最終重複チェックのために name 属性を一時的に付与
                            setattr(update_obj, 'name', segment_name)
                            
                            categories_to_update.append(update_obj)
                            updated_id_set.add(current_id) # 削除対象にしないためにここでIDをマーク
                            
                            # 💡 category_by_id マップを更新 
                            category_by_id[current_id]['parent_id'] = parent_id
                            
                parent_id = current_id # 次のセグメントの親IDを更新

        # 5. 一括更新と削除の実行
        
        # 💥 最終防御: 更新対象リスト内の重複を最終チェック（確定後のキーで）
        final_updates_map: Dict[CategoryCacheKey, PrimaryCategory] = {}
        
        for obj in categories_to_update:
            # obj.name は一時属性
            final_key: CategoryCacheKey = (getattr(obj, 'name', None), obj.parent_id)
            
            if final_key[0] is None:
                continue # nameがない場合はスキップ

            existing_obj = final_updates_map.get(final_key)
            
            # 既に更新リストに、更新後のキーが同じオブジェクトが存在する場合
            # IDの小さいもの（より古い/正しいカテゴリ）のみを残す
            if existing_obj is None or obj.id < existing_obj.id:
                final_updates_map[final_key] = obj
            else:
                # IDが大きい重複オブジェクトは削除対象に回す
                if obj.id not in updated_id_set:
                    categories_to_delete.append(obj.id)
                    updated_id_set.add(obj.id)
        
        final_categories_to_update = list(final_updates_map.values())
        
        total_updates = len(final_categories_to_update)
        total_deletes = len(categories_to_delete)

        if total_updates == 0 and total_deletes == 0:
            self.stdout.write(self.style.NOTICE("更新も削除も必要なカテゴリはありませんでした。"))
            return 0
            
        try:
            with transaction.atomic():
                # 1. 外部キー制約を DEFERRED に設定
                cursor = connection.cursor()
                cursor.execute("SET CONSTRAINTS ALL DEFERRED;") 
                
                unique_delete_ids = list(set(categories_to_delete))

                # 💥 V17 修正: 削除対象の子カテゴリの親IDを、削除前に正しい確定IDに即時更新する
                if unique_delete_ids:
                    
                    children_of_deleted = PrimaryCategory.objects.filter(
                        parent_id__in=unique_delete_ids
                    ).values('id', 'name', 'parent_id')
                    
                    children_to_update: List[PrimaryCategory] = []
                    
                    for child in children_of_deleted:
                        
                        # 削除対象の親IDを参照している子カテゴリの親IDを、
                        # 削除対象の親カテゴリの確定IDに付け替える
                        parent_old_data = category_by_id.get(child['parent_id'])
                        
                        # 削除対象の親カテゴリのキーを取得
                        if parent_old_data:
                            parent_key: CategoryCacheKey = (parent_old_data['name'], parent_old_data['parent_id'])
                            
                            # 削除対象の親カテゴリの確定ID（最も古いID）をキャッシュから取得
                            new_parent_id = id_by_name_parent.get(parent_key)
                            
                            # 確定IDが見つかった場合（削除対象の親が重複レコードの1つであり、その中で最小のID）
                            if new_parent_id is not None and new_parent_id != child['parent_id']:
                                update_obj = PrimaryCategory(
                                    id=child['id'], 
                                    parent_id=new_parent_id # 削除対象の親の確定IDに付け替える
                                )
                                children_to_update.append(update_obj)
                            else:
                                # 適切な確定IDが見つからない場合、ルートに接続（None/NULL）
                                # 💡 parent_id が None の場合、ルートに接続される。
                                update_obj = PrimaryCategory(
                                    id=child['id'], 
                                    parent_id=None 
                                )
                                children_to_update.append(update_obj)
                        
                    if children_to_update:
                        PrimaryCategory.objects.bulk_update(
                            children_to_update, 
                            ['parent_id'], 
                            batch_size=CHUNK_SIZE
                        )
                        self.stdout.write(self.style.WARNING(
                            f"⬆️ 削除対象 ({len(unique_delete_ids):,}) を親に持つ子カテゴリの Parent ID を {len(children_to_update):,} 件、即時付け替えしました。"
                        ))

                # 2. 削除の実行 (親が確定IDに付け替えられた後に実行)
                if unique_delete_ids:
                    PrimaryCategory.objects.filter(id__in=unique_delete_ids).delete()
                    self.stdout.write(self.style.WARNING(
                        f"🗑️ PrimaryCategory の {len(unique_delete_ids):,} 件の重複レコードを削除しました。"
                    ))

                # 3. 更新の実行
                if final_categories_to_update:
                    PrimaryCategory.objects.bulk_update(
                        final_categories_to_update, 
                        ['parent_id'], 
                        batch_size=CHUNK_SIZE
                    )
                    self.stdout.write(self.style.SUCCESS(
                        f"✅ PrimaryCategory の {total_updates:,} 件の Parent ID を最終確定しました。"
                    ))

            return total_updates + total_deletes
            
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ PrimaryCategory への Parent ID 一括更新中にエラー: {e}"))
            raise 

    # --- 5. 処理結果の表示 ---
    
    def _print_final_summary(self, product_count: int, updated_count: int):
        final_category_count = PrimaryCategory.objects.count()
        self.stdout.write("\n--- 5. カテゴリツリー構築処理完了 ---")
        self.stdout.write(f"Product 総件数: {product_count:,} 件")
        self.stdout.write(f"既存カテゴリ総数（最終）: {final_category_count:,} 件")
        self.stdout.write(f"新規登録されたカテゴリセグメント数: {len(self.new_segments_to_create):,} 件")
        self.stdout.write(f"最終確定（Parent ID更新）されたカテゴリ数: {updated_count:,} 件")
        self.stdout.write("------------------------------------")