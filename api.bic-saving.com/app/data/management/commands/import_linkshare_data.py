"""
==============================================================================
FTPサブコマンド: Linkshareデータインポート (import_linkshare_data)
==============================================================================
責務:
    1. データベース内の既存のFTPステージングテーブル (ProductFtpStaging) をクリアする。
    2. LinkshareのFTPサーバーに接続し、MerchantSourceの最終同期日時とファイル更新日時を比較し、
       未同期または更新された製品データファイル (.txt.gz) のリストを取得する (FULLファイル優先)。
    3. 対象ファイルをダウンロード、解凍し、行単位でCSV解析（パイプ区切り）。
    4. 解析された製品データを、OOM対策のため CHUNK_SIZE (5,000件) ごとに
       ステージングテーブル (ProductFtpStaging) へバルクインサート（一括投入）する。
    5. 投入完了後、MerchantSourceの最終同期日時と製品件数を更新し、一時ファイルをクリーンアップする。
    
制約:
    - Productテーブルへのデータ反映・TRUNCATE処理は、このコマンドの責務外であり、
      マスターコマンド (sync_linkshare_master.py) 側で実行される。
    - 特定の巨大マーチャントID (HUGE_MERCHANT_MIDS) はFULLファイルの場合スキップされる。
==============================================================================
"""

import csv
import os
import re
import gzip
import shutil
import time 
import math
import collections
import sys
import ftplib
import json
from io import StringIO
from datetime import datetime, timezone
from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.db.models import F
from typing import List, Tuple, Dict, Any, Optional, Set, Callable

# データベースモデルのインポート (モック定義)
try:
    from data.models import (
        Product, 
        ProductFtpStaging,
        PrimaryCategory,
        ProductCategory,
        MerchantSource,
    )
except ImportError:
    # Django環境外での実行や、モデル定義が利用できない場合のモック定義
    class MockQuerySet:
        def values_list(self, *args, **kwargs): return []
        def filter(self, *args, **kwargs): return self
        def update(self, *args, **kwargs): return 0
        def update_or_create(self, *args, **kwargs): return (None, True)
        def all(self): return self
        def count(self): return 0
        def delete(self, *args, **kwargs): return (0, {})
        def values(self, *fields): return [] 
        def __iter__(self): return iter([]) 

    class MockManager:
        def __init__(self, model_name): self.model_name = model_name
        def all(self): return MockQuerySet()
        def filter(self, *args, **kwargs): return MockQuerySet()
        def count(self): return 0
        def bulk_create(self, objs, **kwargs): return objs
        def get(self, *args, **kwargs): raise MerchantSource.DoesNotExist("Mock DoesNotExist")
        def create(self, **kwargs): pass
     
    class MockProduct: objects = MockManager('Product')
    class MockProductFtpStaging: 
        objects = MockManager('ProductFtpStaging')
        def __init__(self, **kwargs): pass
    class MockPrimaryCategory: 
        objects = MockManager('PrimaryCategory')
        def __init__(self, **kwargs): pass
    class MockProductCategory: objects = MockManager('ProductCategory')
    class MockMerchantSource: 
        objects = MockManager('MerchantSource')
        DoesNotExist = type('DoesNotExist', (Exception,), {}) 
        def __init__(self, **kwargs): 
            self.merchant_id = kwargs.get('merchant_id')
            self.merchant_name = kwargs.get('merchant_name')
            self.last_synced_at = kwargs.get('last_synced_at')
            self.product_count = kwargs.get('product_count') # ★ product_count をモックに追加
        def save(self, **kwargs): pass
    
    
    Product = MockProduct
    ProductFtpStaging = MockProductFtpStaging 
    PrimaryCategory = MockPrimaryCategory
    ProductCategory = MockProductCategory
    MerchantSource = MockMerchantSource

# ==============================================================================
# 接続・ファイル設定 (FTP)
# ==============================================================================
FTP_HOST = os.getenv("LS_3750988_HOST", "ftp.example.com") 
FTP_USER = os.getenv("LS_3750988_USER", "user") 
FTP_PASS = os.getenv("LS_3750988_PASS", "pass") 
FTP_PORT = 21 

FULL_DATA_PATTERN = r"(\d+)_3750988_mp\.txt\.gz$"
DELTA_DATA_PATTERN = r"(\d+)_3750988_delta\.txt\.gz$"
# MID: 2880 (HMV) と MID: 53442 (ココデカウ) をOOM対策のためスキップ対象に追加
HUGE_MERCHANT_MIDS: Set[str] = {"46164", "2880", "53442"} 

# Linkshare CSV カラムインデックスの定数化
CSV_IDX_PRODUCT_ID = 0
CSV_IDX_PRODUCT_NAME = 1 
CSV_IDX_SKU = 2
CSV_IDX_PRIMARY_CATEGORY_TEXT = 3
CSV_IDX_SECONDARY_CATEGORY_TEXT = 4
CSV_IDX_PRODUCT_URL = 5
CSV_IDX_IMAGE_URL = 6
CSV_IDX_SHORT_DESCRIPTION = 7 
CSV_IDX_DESCRIPTION = 8
CSV_IDX_PRICE = 12 
CSV_IDX_SALE_PRICE = 13 
CSV_IDX_MANUFACTURER_NAME_CSV = 20 # CSVからのメーカー/ブランド名 (Product.maker_name用)

MIN_COLUMNS = 14 
CHUNK_SIZE = 5000 # チャンクサイズはDB投入時に使用 (batch_size)
FTP_TIMEOUT = 180 

ProductData = collections.namedtuple(
    "ProductData", 
    [
        "product_id", 
        "name", "sku", 
        "csv_maker_brand_name", 
        "price", "sale_price", 
        "description", "short_description", 
        "product_url", "image_url",
        "primary_category_text", 
        "secondary_category_text", 
        "mid", 
        "product_instance"
    ]
)

# ==============================================================================
# Django 管理コマンドクラス定義
# ==============================================================================

class Command(BaseCommand):
    help = 'Linkshare FTPから製品データをダウンロード、解析し、DBのステージングテーブルに投入します。'
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
      
        self.all_products_to_save: List[Dict[str, Any]] = [] 
        self.processed_files: List[Dict[str, Any]] = []
        self.total_processed_upserted = 0 
        self.report_results: List[Dict[str, Any]] = []
        self.target_files_cache: List[Tuple[str, str, str, float]] = [] 
     
        self.force_reload = False 
     
        self.merchant_name_cache: Dict[str, str] = {}
        # ★ 追加: ファイルごとのチャンク投入回数を追跡するためのカウンター
        self.chunk_count_by_file = 0 

    # ----------------------------------------------------------------------
    # 初期化/引数
    # ----------------------------------------------------------------------

    def _load_merchant_name_cache(self):
        """MerchantSourceテーブルからMIDと名称の対応をキャッシュする"""
        if MerchantSource.__name__.startswith("Mock"): return
        
        try:
            merchants = MerchantSource.objects.filter(source='FTP').values('merchant_id', 'merchant_name')
     
            self.merchant_name_cache = {
                m['merchant_id']: m['merchant_name'] 
                for m in merchants
            }
            self.stdout.write(f"-> MerchantSourceキャッシュをロードしました。件数: {len(self.merchant_name_cache):,}")
    
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ MerchantSourceキャッシュの読み込みに失敗しました: {e}"))

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument(
            '--force-reload',
            action='store_true',
            dest='force_reload', 
            help='MerchantSourceの最終同期日時を無視し、全ファイルを強制的に処理対象とします。'
        )

    # ----------------------------------------------------------------------
    # ユーティリティ群
    # ----------------------------------------------------------------------
    
    def _sanitize_category_text(self, text: str) -> str:
        """
        カテゴリテキストから不要な文字を削除し、一貫性のあるセパレータに置換する
        (API側の正規化処理に任せるため、~~の置換は行わない)
        """
        if not text: return ""
        sanitized = text.strip()
        if sanitized.lower() in ["none", "null", "n/a", ""]: return ""
        return sanitized

    def _get_top_level_category_name(self, primary_text: str) -> str:
        """Primary Categoryの最上位（トップレベル）カテゴリ名を取得する"""
        sanitized = self._sanitize_category_text(primary_text)
        # Linkshareのデフォルトセパレータ '~~' を使用して分割
        return sanitized.split('~~', 1)[0].strip() if sanitized else ""

    def _get_category_components(self, primary: str, secondary: str) -> Tuple[str, str, str]:
        """
        FTPのPrimary/Secondary Categoryから、ProductFtpStagingに必要な3つの構成要素を生成する
        """
        sanitized_primary = self._sanitize_category_text(primary)
        sanitized_secondary = self._sanitize_category_text(secondary)
        
        main_category = self._get_top_level_category_name(primary)
        
        sub_category = sanitized_secondary 
        
        # primary_category_text は APIデータ形式（メインカテゴリ > サブカテゴリ）に統合する
        if main_category and sub_category:
            # Primaryのトップレベル + Secondary全体でパスを構成
            full_path = f"{main_category} > {sanitized_secondary}"
        elif main_category:
            full_path = main_category
        else:
            full_path = ""
            
        return full_path, main_category, sub_category
      
    def _parse_price(self, price_str: str) -> float:
        if not price_str: return 0.0
        try: return float(re.sub(r'[^\d.]', '', price_str))
        except ValueError: return 0.0

    def _get_ftp_client(self) -> Optional[ftplib.FTP]:
        # FTP接続ロジック
        if not all([FTP_HOST, FTP_USER, FTP_PASS]):
            self.stderr.write(self.style.ERROR("❌ FTP認証情報が不足しています。（環境変数: LS_3750988_HOST/USER/PASS）"))
            return None
        ftp_client = None
        try:
            ftp_client = ftplib.FTP(timeout=FTP_TIMEOUT)
            ftp_client.connect(FTP_HOST, FTP_PORT)
            ftp_client.login(FTP_USER, FTP_PASS)
            return ftp_client
        except ftplib.all_errors as e:
            self.stderr.write(self.style.ERROR(f"❌ FTP接続に失敗しました: {type(e).__name__} - {e}"))
            if ftp_client:
                try: ftp_client.quit() 
                except Exception: pass
            return None
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ FTP接続中に予期せぬエラー: {type(e).__name__} - {e}"))
            return None
        
    def _get_all_files(self, ftp: ftplib.FTP) -> List[Tuple[str, str, str, float]]:
        # ファイルリスト取得ロジック
        self.stdout.write(self.style.NOTICE("🔍 FTPサーバー上の対象ファイルリストを取得中..."))
        last_sync_times = {}
        if not MerchantSource.__name__.startswith("Mock"):
            sync_times = MerchantSource.objects.filter(source='FTP').values('merchant_id', 'last_synced_at')
            last_sync_times = {
                item['merchant_id']: item['last_synced_at'].astimezone(timezone.utc).replace(microsecond=0)
                for item in sync_times if item['last_synced_at']
            }
        self.stdout.write(f"-> MerchantSourceから {len(last_sync_times)} 件の最終同期日時を取得しました。")

        try: file_names = ftp.nlst()
        except Exception: return []

        ftp.voidcmd('TYPE I')
        mid_file_details: Dict[str, Tuple[str, str, float]] = {} 

        for filename in file_names:
            match_full = re.match(FULL_DATA_PATTERN, filename)
            match_delta = re.match(DELTA_DATA_PATTERN, filename)
            match = match_full or match_delta
            if not match: continue 
            
            current_id = match.group(1)
            file_type = "FULL" if match_full else "DELTA"
            mtime_ts: float = 0.0 
            mtime_dt_utc: Optional[datetime] = None

            try:
                mtime_response = ftp.sendcmd('MDTM ' + filename)
                if mtime_response.startswith('213 '):
                    mtime_str = mtime_response[4:].strip()
                    mtime_dt_naive = datetime.strptime(mtime_str, '%Y%m%d%H%M%S')
                    mtime_dt_utc = mtime_dt_naive.replace(tzinfo=timezone.utc).replace(microsecond=0)
                    mtime_ts = mtime_dt_utc.timestamp()
            except Exception as e:
                pass
            
            last_synced = last_sync_times.get(current_id)
            
            if not self.force_reload:
                if last_synced and mtime_dt_utc:
                    if mtime_dt_utc <= last_synced:
                        self.stdout.write(self.style.NOTICE(
                            f"-> [スキップ] MID: {current_id} ({filename}) は更新されていません。"
                            f"(FTP最終更新: {mtime_dt_utc.strftime('%Y-%m-%d %H:%M:%S')} <= DB最終同期: {last_synced.strftime('%Y-%m-%d %H:%M:%S')})"
                        ))
                        continue 

            # フルロードファイルが優先
            if current_id not in mid_file_details and mtime_ts > 0.0:
                mid_file_details[current_id] = (filename, file_type, mtime_ts)
            elif mtime_ts > 0.0:
                existing_filename, existing_type, existing_ts = mid_file_details[current_id]
                # FULLファイルはDELTAファイルを上書き
                if file_type == "FULL" and existing_type == "DELTA":
                    mid_file_details[current_id] = (filename, file_type, mtime_ts)
                # ファイルタイプが同じ場合は、より新しい方を優先
                elif file_type == existing_type and mtime_ts > existing_ts:
                    mid_file_details[current_id] = (filename, file_type, mtime_ts)

        final_list = [(current_id, details[0], details[1], details[2]) for current_id, details in mid_file_details.items()]

        self.stdout.write(self.style.SUCCESS(
            f"\n✅ 処理対象として {len(final_list)} 件のファイルを特定しました。"
        ))
        return sorted(final_list, key=lambda x: x[0])


    # ----------------------------------------------------------------------
    # データ処理群
    # ----------------------------------------------------------------------
   
    
    def _clear_existing_data(self):
        """データベースのFTPステージングテーブルを空にする"""
        self.stdout.write(self.style.NOTICE("🧹 既存のFTPステージングデータとMerchantSourceをクリア中..."))
        
        if ProductFtpStaging.__name__.startswith("Mock"):
            self.stdout.write(self.style.WARNING("⚠️ モック環境のため、DBクリアはスキップされます。"))
            return

        with transaction.atomic():
            product_count = ProductFtpStaging.objects.all().count()
            if product_count > 0:
                ProductFtpStaging.objects.all().delete()
                self.stdout.write(self.style.SUCCESS(f"✅ ProductFtpStaging テーブルから {product_count:,} 件のデータを削除しました。"))
            pass # MerchantSourceのクリアは通常行わない

        self.stdout.write(self.style.NOTICE("--- FTPステージングデータクリア完了 ---"))

    # ★ 修正：product_count 引数を追加し、DB更新ロジックを修正
    def _update_merchant_source(self, mid: str, merchant_name_from_csv_header: str, merchant_name_from_csv_data: str, file_mtime_ts: float, product_count: int):
        """MerchantSourceのマーチャント名、最終同期日時、および製品件数を更新し、キャッシュを更新する。"""
        if MerchantSource.__name__.startswith("Mock"): return

        final_merchant_name = (
            merchant_name_from_csv_header or 
            merchant_name_from_csv_data or 
            f"MID: {mid}"
        )
        
        try:
            update_fields = ['last_synced_at', 'product_count'] # ★ 'product_count' を追加
            sync_dt_utc = datetime.fromtimestamp(file_mtime_ts, tz=timezone.utc).replace(microsecond=0)

            source_obj, created = MerchantSource.objects.get_or_create(
                merchant_id=mid,
                defaults={
                    'merchant_name': final_merchant_name,
                    'last_synced_at': sync_dt_utc,
                    'product_count': product_count, # ★ 'product_count' を追加
                    'source': 'FTP'
                }
            )
            
            if not created:
                if source_obj.merchant_name != final_merchant_name:
                    source_obj.merchant_name = final_merchant_name
                    update_fields.append('merchant_name')
                
                source_obj.last_synced_at = sync_dt_utc 
                source_obj.product_count = product_count # ★ product_count を更新
                source_obj.save(update_fields=update_fields)
            
            self.stdout.write(
                # ★ 修正：件数を表示に追加
                f"-> MID {mid}: MerchantSourceを更新しました。名称: '{final_merchant_name}', 同期日時: {sync_dt_utc.strftime('%Y-%m-%d %H:%M:%S')}, 件数: {product_count:,}"
            )
            
            self.merchant_name_cache[mid] = final_merchant_name
            
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ MerchantSourceの更新中にエラーが発生しました (MID: {mid}): {e}"))

    # OOM対策: 蓄積されたデータをDBに投入し、メモリを解放する（汎用化）
    def _perform_pending_bulk_upsert(self) -> int:
        """
        self.all_products_to_save に蓄積された全データをDBに投入し、リストをクリアする。
        OOM回避のため、この処理はCHUNK_SIZEに達するたびに、またはファイルの終端で実行される。
        """
        total_products_count = len(self.all_products_to_save)
        if not total_products_count:
            return 0

        if ProductFtpStaging.__name__.startswith("Mock"):
            self.all_products_to_save.clear()
            return 0
        
        self.chunk_count_by_file += 1 # ★ チャンク投入回数をインクリメント
        
        # 1. ProductFtpStaging モデルのインスタンスリストを作成 (メモリ消費のボトルネックをCHUNK_SIZEに抑制)
        products_to_create = [
            ProductFtpStaging(
                product_id=p['product_id'],
                product_name=p['product_name'], 
                sku=p['sku'],
                manufacturer_name=p['manufacturer_name'],
                maker_name=p['maker_name'],
                manufacturer_id=p['manufacturer_id'], 
                price=p['price'],
                original_price=p['original_price'], 
                description=p['description'],
                product_url=p['product_url'],
                image_url=p['image_url'],
                primary_category_text=p['primary_category_text'], 
                main_category_name=p['main_category_name'],
                sub_category_text=p['sub_category_text'],
            ) for p in self.all_products_to_save
        ]

        total_created = 0
        
        try:
            with transaction.atomic():
                # bulk_createは、バッチサイズCHUNK_SIZEで実行
                created_count_batch = ProductFtpStaging.objects.bulk_create(
                    products_to_create, 
                    batch_size=CHUNK_SIZE, 
                    ignore_conflicts=True 
                )
            total_created = len(created_count_batch)
            # ★ チャンク投入回数を表示に追加
            self.stdout.write(f"-> [DB投入][チャンク #{self.chunk_count_by_file}] チャンク投入完了。件数: {total_created:,} 件 (バッチサイズ: {CHUNK_SIZE:,})")
            
        except Exception as e:
            self.stderr.write(self.style.ERROR(
                f"❌ DB投入中に致命的なエラーが発生しました: {type(e).__name__} - {e}。"
                f"このチャンクはスキップされました。"
            ))
            
        # 重要なステップ: メモリ解放
        self.all_products_to_save.clear() 
        return total_created


    # OOM対策: CHUNK_SIZEを超えたら即座に投入するロジックを導入
    def _accumulate_data(self, products_to_accumulate: List[ProductData], mid: str):
        """
        ProductDataのリストを受け取り、DB投入用リストに蓄積する。
        CHUNK_SIZEを超えたら、_perform_pending_bulk_upsertを呼び出してDBに投入・メモリを解放する。
        """
        if not products_to_accumulate: return
        
        merchant_official_name = self.merchant_name_cache.get(mid, f"MID: {mid}")
        
        for product_data in products_to_accumulate:
        
            product_dict = product_data._asdict()
            
            # 1. フィールド名をProductFtpStagingモデルに合わせてリネーム/マッピング
            product_dict['product_name'] = product_dict.pop('name')
            product_dict['manufacturer_id'] = product_dict.pop('mid') 
            product_dict['original_price'] = product_dict.pop('sale_price') 

            
            # メーカー/ブランド名マッピング
            product_dict['manufacturer_name'] = merchant_official_name 
            product_dict['maker_name'] = product_dict.pop('csv_maker_brand_name') 
            
            # 2. カテゴリ統合ロジックの実行
            primary_text = product_dict['primary_category_text']
            secondary_text = product_dict.pop('secondary_category_text')
            
            full_path, main_category, sub_category = self._get_category_components(
                primary_text, 
                secondary_text
            )
            
            product_dict['primary_category_text'] = full_path     # API互換のフルパス
            product_dict['main_category_name'] = main_category    # トップレベルカテゴリ
            product_dict['sub_category_text'] = sub_category      # セカンダリカテゴリ（Linkshareそのまま）
            
            product_dict.pop('short_description', None) 
            product_dict.pop('product_instance', None) 
            
            # 3. リストに蓄積
            self.all_products_to_save.append(product_dict)
            
            # 4. CHUNK_SIZEを超えたら即座に投入し、メモリを解放
            if len(self.all_products_to_save) >= CHUNK_SIZE:
                self._perform_pending_bulk_upsert()
            
        self.total_processed_upserted += len(products_to_accumulate)

    # ★ 修正: 戻り値にマーチャント名と製品件数を追加
    def _process_file_data(self, file_path: str, mid: str, file_type: str, initial_merchant_name: str, file_mtime_ts: float) -> Tuple[str, int]:
        """
        単一の.txtファイルを読み込み、データを抽出し、データを蓄積する。
        マーチャント名と投入製品件数を返却する。
        """
        self.stdout.write(f"-> MID {mid}: CSV解析とデータ抽出を開始...")
        
        # ★ 追加: ファイル処理開始時にチャンクカウンターをリセット
        self.chunk_count_by_file = 0 

        products_to_save: List[ProductData] = []
        rows_processed = 0
        rows_skipped_cols = 0 
        rows_skipped_id = 0
        merchant_name_from_header = initial_merchant_name 
        merchant_name_from_data = "" 
        
        file_handle = None 
        try:
            # 1. CSVファイルを読み込み、データを抽出
            file_handle = open(file_path, 'r', encoding='utf-8', errors='ignore')
            reader = csv.reader(file_handle, delimiter='|', quotechar='"')
            
            try:
                # 1.1 ヘッダー行スキップとマーチャント名の取得
                header_row = next(reader, None)
                if header_row and header_row[0] == 'HDR' and len(header_row) >= 3:
                    extracted_name = header_row[2].strip()
                    if extracted_name:
                        merchant_name_from_header = extracted_name 
                    self.stdout.write(f"-> MID {mid}: ヘッダーからマーチャント名を抽出: '{merchant_name_from_header}'")
            except Exception: pass
            
            for row in reader:
                if not row or row[0] == 'TRL': break 
                rows_processed += 1
       
                current_len = len(row) 
      
                if current_len < MIN_COLUMNS:
                    rows_skipped_cols += 1
                    continue
           
                
                try:
                    # データ抽出ロジック
                    product_id = row[CSV_IDX_PRODUCT_ID].strip()
                    if not product_id: 
                        rows_skipped_id += 1
                        continue 
                    
                    price = self._parse_price(row[CSV_IDX_PRICE])
                    sale_price = self._parse_price(row[CSV_IDX_SALE_PRICE])
               
                    current_price = sale_price if sale_price > 0.0 else price
                    csv_maker_brand_name = row[CSV_IDX_MANUFACTURER_NAME_CSV].strip() if len(row) > CSV_IDX_MANUFACTURER_NAME_CSV else ""
                    
                    if csv_maker_brand_name and merchant_name_from_data == "":
                        merchant_name_from_data = csv_maker_brand_name
                    
                    product_data = ProductData(
                        product_id=product_id,
                        name=row[CSV_IDX_PRODUCT_NAME].strip(),
                        sku=row[CSV_IDX_SKU].strip(),
                        csv_maker_brand_name=csv_maker_brand_name[:255], 
                        price=current_price, 
                        sale_price=sale_price, 
                        description=row[CSV_IDX_DESCRIPTION].strip()[:4096],
                        short_description=row[CSV_IDX_SHORT_DESCRIPTION].strip()[:2048], 
                        product_url=row[CSV_IDX_PRODUCT_URL].strip()[:2048],
                        image_url=row[CSV_IDX_IMAGE_URL].strip()[:2048],
                        primary_category_text=row[CSV_IDX_PRIMARY_CATEGORY_TEXT].strip(),
                        secondary_category_text=row[CSV_IDX_SECONDARY_CATEGORY_TEXT].strip(),
                        mid=mid,
                        product_instance=None 
                    )
                    products_to_save.append(product_data)
                except Exception as e:
                    self.stderr.write(self.style.WARNING(f"⚠️ MID {mid} の行処理中にエラー: {type(e).__name__} - {e} - 行: {rows_processed}"))
                    continue
            
        finally:
            # ファイルハンドルを確実にクローズ
            if file_handle:
                file_handle.close()

        # 2. MerchantSource の最終同期日時と名前を確定させる (更新はhandleで行う)
        # self._update_merchant_source の呼び出しは handle メソッドに移動しました。
        final_merchant_name = merchant_name_from_header or merchant_name_from_data or initial_merchant_name

        # 3. データをグローバルリストに蓄積（この中でチャンク投入が発生）
        self._accumulate_data(products_to_save, mid)
        
        # ファイル終端で、残ったデータを確実に投入し、メモリをクリアする
        remaining_count = len(self.all_products_to_save)
        if remaining_count > 0:
            self._perform_pending_bulk_upsert()
            self.stdout.write(f"-> MID {mid}: ファイル終端の残りの {remaining_count:,} 件を投入し、メモリを解放しました。")

        # 4. 有効件数を取得
        products_count = len(products_to_save)

        self.processed_files.append({
            'id': mid, 'type': file_type, 'name': final_merchant_name, 
            'count': products_count, 'total_rows': rows_processed,
            # ★ チャンク数をレポートに追加
            'chunk_count': self.chunk_count_by_file 
        })
        
        self.stdout.write(self.style.NOTICE(
            f"-> MID {mid}: 総行数 {rows_processed:,} 件。"
            f"有効件数 {products_count:,} 件 (投入チャンク数: {self.chunk_count_by_file} 回)。"
        ))
        self.stdout.write(self.style.SUCCESS(f"✅ MID {mid}: 解析・投入完了。"))
        
        # ★ 修正: マーチャント名と製品件数を返却
        return final_merchant_name, products_count


    # この関数は、ファイル処理中の逐次投入により不要になるため、空にする
    def _perform_final_bulk_upsert(self):
        """全データ蓄積後の最終投入処理は、逐次投入ロジックにより不要となりました。"""
        pass


    # ----------------------------------------------------------------------
    # メイン処理（handle）
    # ----------------------------------------------------------------------

    def handle(self, *args, available_mids: Set[str] = None, **options):
        
        self.force_reload = options.get('force_reload', False)
        
        self._clear_existing_data()
        self._load_merchant_name_cache() 
        
        if self.force_reload:
            self.stdout.write(self.style.WARNING("⚠️ --force-reload オプションが指定されたため、最終同期日時を無視し全ファイルを処理します。"))
        
        self.report_results.clear()
        
        try:
            
            # 1. ファイルリストの取得
            self.stdout.write(self.style.NOTICE("--- 1. ファイルリスト取得フェーズを開始 ---"))

            target_files: List[Tuple[str, str, str, float]] 
            ftp_for_list = self._get_ftp_client() 
            if not ftp_for_list: return
  
            try:
                target_files = self._get_all_files(ftp_for_list) 
                ftp_for_list.quit() 
                self.stdout.write("🌐 ファイルリスト取得用のFTP接続をクローズしました。")
            except Exception as e:
                self.stderr.write(self.style.ERROR(f"❌ ファイルリスト取得中にエラーが発生しました: {e}"))
                return
                
            if not target_files:
                self.stdout.write(self.style.NOTICE("処理対象ファイルがないため、終了します。"))
                return
                
            # ★ 追加: 全ファイル数を取得
            total_files = len(target_files)

            # 2. ダウンロードと処理フェーズ
            self.stdout.write(self.style.NOTICE("\n--- 2. ダウンロードと処理フェーズを開始 ---"))
            MAX_RETRIES = 3 
            
            for file_index, (mid, filename, file_type, file_mtime_ts) in enumerate(target_files):
                
                # ★ 追加: 現在の処理インデックス (1-based) を取得
                current_index = file_index + 1
              
                merchant_name_placeholder = self.merchant_name_cache.get(mid, f"MID: {mid}")

                # 巨大ファイルスキップロジック
                if mid in HUGE_MERCHANT_MIDS and file_type == "FULL":
                    self.stdout.write(self.style.WARNING(
                        f"\n[{current_index}/{total_files}] [スキップ] MID: {mid} は巨大ファイル設定のためスキップされました。"
                    ))
                    self.report_results.append({
                        'id': mid, 'type': file_type, 
                        'status': '❌ 巨大ファイルスキップ',
                        'name': merchant_name_placeholder, 'count': 0
                    })
                    continue
                
                size_formatted = "N/A" 
                # ★ 修正: 全MID中の取得番号を表示
                self.stdout.write(self.style.NOTICE(
                    f"\n[{current_index}/{total_files}] [処理開始] MID: {mid}, ファイル: {filename} ({size_formatted})"
                ))

                local_file_path_gz = f"/tmp/{filename}"
                local_file_path_txt = local_file_path_gz.replace(".gz", "")
  
                is_successful_download = False
                is_successful_process = False
                last_error: Optional[Exception] = None
                ftp_client: Optional[ftplib.FTP] = None
            
                # ダウンロード/解凍ロジック
                for attempt in range(MAX_RETRIES):
                    try:
                        ftp_client = self._get_ftp_client() 
                        if not ftp_client: break
                        self.stdout.write(f"-> MID {mid}: ファイルのダウンロードを開始 (試行 {attempt + 1}/{MAX_RETRIES})...")
                    
                        with open(local_file_path_gz, 'wb') as local_file:
                            ftp_client.retrbinary(f'RETR {filename}', local_file.write)
                        
                        # 接続を切断して解放
                        ftp_client.quit()
                        ftp_client = None

                        self.stdout.write(f"-> MID {mid}: ファイルの解凍を開始...")
                        with gzip.open(local_file_path_gz, 'rb') as f_in:
                            with open(local_file_path_txt, 'wb') as f_out:
                                shutil.copyfileobj(f_in, f_out)
                        self.stdout.write(self.style.SUCCESS(f"✅ MID {mid}: ダウンロード/解凍完了"))
                
                        is_successful_download = True
                        break 
                    except ftplib.all_errors as e:
                        last_error = e
                        self.stderr.write(self.style.WARNING(f"⚠️ MID {mid}: FTPエラー (リトライ {attempt + 1}): {type(e).__name__} - {e}"))
                        if ftp_client:
                            try: ftp_client.quit() 
                            except Exception: pass
                        time.sleep(5) 
                    except Exception as e:
                        last_error = e
                        self.stderr.write(self.style.ERROR(f"❌ MID {mid}: ダウンロード/解凍中に致命的なエラー: {type(e).__name__} - {e}"))
                        break 
                
                if is_successful_download:
                    try:
                        # 3. CSVの解析、MerchantSourceの更新、データの逐次投入
                        # ★ 修正: _process_file_dataから件数を受け取る
                        merchant_name_final, product_count = self._process_file_data(
                            local_file_path_txt, mid, file_type, merchant_name_placeholder, file_mtime_ts
                        )
                        
                        # ★ 新規: MerchantSourceの更新をここに移動し、件数を渡す
                        self._update_merchant_source(
                            mid=mid, 
                            merchant_name_from_csv_header=merchant_name_final, 
                            merchant_name_from_csv_data="", 
                            file_mtime_ts=file_mtime_ts,
                            product_count=product_count # ★ 件数を渡す
                        )

                        is_successful_process = True
                    except Exception as e:
                        last_error = e
                        self.stderr.write(self.style.ERROR(f"❌ MID {mid}: CSV処理中にエラーが発生しました: {type(e).__name__} - {e}"))

                    # 一時ファイルのクリーンアップ
                    if os.path.exists(local_file_path_gz): os.remove(local_file_path_gz)
                    if os.path.exists(local_file_path_txt): os.remove(local_file_path_txt)
                    self.stdout.write("-> 一時ファイルのクリーンアップ完了。")
                
                if not is_successful_download or not is_successful_process:
                    status = f"❌ ダウンロード失敗: {type(last_error).__name__}" if not is_successful_download else f"❌ CSV処理失敗: {type(last_error).__name__}"
                    self.report_results.append({
                        'id': mid, 'type': file_type, 'status': status,
                        'name': merchant_name_placeholder, 'count': 0
                    })
            
            # 3. データベース一括投入フェーズは、ファイル処理中に完了済み。
            self._perform_final_bulk_upsert() # 空の関数

            # 4. 最終レポート
            self.stdout.write(self.style.NOTICE("\n--- 5. 最終処理レポート ---"))
          
            self.stdout.write(f"ProductFtpStaging への合計製品投入数: {self.total_processed_upserted:,} 件")
            
            for data in self.processed_files:
                status = '✅ 成功' 
                # ★ 修正: 最終レポートに投入チャンク数を表示
                self.stdout.write(f"- MID {data['id']} ({data['name']}): {self.style.SUCCESS(status)} (処理行数: {data['total_rows']:,}, 有効件数: {data['count']:,}, チャンク数: {data.get('chunk_count', 'N/A')})")

            self.stdout.write("\n--- FTPステージング処理を終了します ---")

        except Exception as e:
            self.stderr.write(self.style.ERROR(f"\nFATAL: 処理中に致命的なエラーが発生しました: {type(e).__name__} - {e}"))