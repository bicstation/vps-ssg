# 💡 このスクリプトが配置される想定のファイルパス（コードではない）
# /var/www/api.bic-saving.com/app/data/management/commands/import_linkshare_data.py

"""
================================================================================
📜 スクリプトの目的と概要 (Mission Statement) 📜
================================================================================

1. 【主目的】Linkshare FTPサーバーから製品データファイル（*.txt.gz）を取得し、
   解凍・解析した上で、データベースの**ステージングテーブル (ProductFtpStaging)**へ一括で投入・更新（Upsert）すること。

2. 【実行制御】`--force-reload` オプションが指定された場合、MerchantSourceの最終同期日時を無視し、
   全ファイルを強制的に処理対象とする。

3. 【データ投入先】FTPから取得したデータは、最終マスタである **Product** テーブルには直接投入せず、
   **ProductFtpStaging** テーブルにのみ格納する。Productへのマージ処理は別コマンドに委譲する。

4. 【データマッピング】
   - ProductFtpStaging.manufacturer_name には MerchantSourceの正式名称をマッピングする。
   - ProductFtpStaging.maker_name には CSVのインデックス20番目の商品レベルのブランド/メーカー名をマッピングする。
   - カテゴリ情報（primary_category_text, sub_category_text, main_category_name）を抽出・計算し、保存する。

================================================================================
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

# 💡 データベースモデルのインポート
try:
    from data.models import (
        Product,            
        ProductFtpStaging,  # ★ FTPデータを投入するステージングテーブル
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
        def delete(self): return (0, {})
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
        def save(self, **kwargs): pass
    
    
    Product = MockProduct
    ProductFtpStaging = MockProductFtpStaging 
    PrimaryCategory = MockPrimaryCategory
    ProductCategory = MockProductCategory
    MerchantSource = MockMerchantSource


# ==============================================================================
# 接続・ファイル設定 (FTP)
# ==============================================================================
# 環境変数からFTP接続情報を取得
FTP_HOST = os.getenv("LS_3750988_HOST", "ftp.example.com") 
FTP_USER = os.getenv("LS_3750988_USER", "user") 
FTP_PASS = os.getenv("LS_3750988_PASS", "pass") 
FTP_PORT = 21 

# ファイル名パターンをフルとデルタで定義
FULL_DATA_PATTERN = r"(\d+)_3750988_mp\.txt\.gz$"
DELTA_DATA_PATTERN = r"(\d+)_3750988_delta\.txt\.gz$"
HUGE_MERCHANT_MIDS: Set[str] = {"46164"} 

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
CSV_IDX_MANUFACTURER_NAME_CSV = 20 # ⭐️ CSVからのメーカー/ブランド名 (Product.maker_name用)

MIN_COLUMNS = 14 
CHUNK_SIZE = 5000 # ★ チャンクサイズはDB投入時に使用 (batch_size)
FTP_TIMEOUT = 180 

# ProductData namedtupleは、CSVから読み込んだ直後のデータを保持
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
        
        # 最終的にDBに投入する、ProductFtpStagingモデルのフィールド名に合わせた辞書リスト
        self.all_products_to_save: List[Dict[str, Any]] = [] 
        # PrimaryCategory, ProductCategoryはマージコマンドでまとめて処理するため、ここでは集計しない
        self.processed_files: List[Dict[str, Any]] = []
        self.total_processed_upserted = 0 
        self.report_results: List[Dict[str, Any]] = []
        self.target_files_cache: List[Tuple[str, str, str, float]] = [] 
        self.force_reload = False 
        
        # MerchantSourceの名称をキャッシュ (MID -> 名称)
        self.merchant_name_cache: Dict[str, str] = {}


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
        if not text: return ""
        sanitized = text.strip()
        if sanitized.lower() in ["none", "null", "n/a", ""]: return ""
        return sanitized

    def _get_top_level_category_name(self, primary_text: str) -> str:
        sanitized = self._sanitize_category_text(primary_text)
        return sanitized.split('~~', 1)[0].strip() if sanitized else ""

    def _get_full_category_path_segments(self, primary: str, secondary: str) -> Tuple[str, List[str]]:
        segments = []
        top_primary = self._get_top_level_category_name(primary)
        if top_primary: segments.append(top_primary)
        
        sanitized_secondary = self._sanitize_category_text(secondary)
        if sanitized_secondary:
            secondary_segments = [s.strip() for s in sanitized_secondary.split('~~') if s.strip()]
            segments.extend(secondary_segments)

        segments = list(collections.OrderedDict.fromkeys(segments))
        
        full_primary_text = self._sanitize_category_text(primary)
        full_path = full_primary_text
        if sanitized_secondary:
            if full_path: full_path += "~~" + sanitized_secondary
        else: full_path = sanitized_secondary 
        
        return full_path, segments
    
    def _parse_price(self, price_str: str) -> float:
        if not price_str: return 0.0
        try: return float(re.sub(r'[^\d.]', '', price_str))
        except ValueError: return 0.0

    def _get_ftp_client(self) -> Optional[ftplib.FTP]:
        """FTP接続を確立し、ftplib.FTPオブジェクトを返す"""
        if not all([FTP_HOST, FTP_USER, FTP_PASS]):
            self.stderr.write(self.style.ERROR("❌ FTP接続情報が環境変数で設定されていません。"))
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
        """
        FTPサーバー上の対象ファイルをリストアップし、MerchantSourceとタイムスタンプ比較を行い、
        処理すべきファイルのみを抽出する。(mtimeはUNIX timestampとして返す)
        """
        self.stdout.write(self.style.NOTICE("🔍 FTPサーバー上の対象ファイルリストを取得中..."))
        
        # 1. MerchantSourceから最終同期日時を取得 (UTC)
        last_sync_times = {}
        if not MerchantSource.__name__.startswith("Mock"):
            sync_times = MerchantSource.objects.filter(
                source='FTP'
            ).values('merchant_id', 'last_synced_at')
            last_sync_times = {
                item['merchant_id']: item['last_synced_at'].astimezone(timezone.utc).replace(microsecond=0)
                for item in sync_times if item['last_synced_at']
            }
        self.stdout.write(f"-> MerchantSourceから {len(last_sync_times)} 件の最終同期日時を取得しました。")

        # 2. FTPファイルリストを取得
        try: file_names = ftp.nlst()
        except Exception: return []

        ftp.voidcmd('TYPE I')
        mid_file_details: Dict[str, Tuple[str, str, float]] = {} # (filename, file_type, mtime_ts)

        for filename in file_names:
            match_full = re.match(FULL_DATA_PATTERN, filename)
            match_delta = re.match(DELTA_DATA_PATTERN, filename)
            match = match_full or match_delta
            if not match: continue 
            
            current_id = match.group(1)
            file_type = "FULL" if match_full else "DELTA"
            
            mtime_ts: float = 0.0 # UNIX timestamp
            mtime_dt_utc: Optional[datetime] = None

            try:
                # MDTMで更新日時を取得 (YYYYMMDDhhmmss形式, UTC)
                mtime_response = ftp.sendcmd('MDTM ' + filename)
                if mtime_response.startswith('213 '):
                    mtime_str = mtime_response[4:].strip()
                    mtime_dt_naive = datetime.strptime(mtime_str, '%Y%m%d%H%M%S')
                    mtime_dt_utc = mtime_dt_naive.replace(tzinfo=timezone.utc).replace(microsecond=0)
                    mtime_ts = mtime_dt_utc.timestamp()
            except Exception as e:
                # MDTMコマンドが失敗した場合 (多くのサーバーで利用可能だが、エラーを握りつぶす)
                pass
            
            # 3. タイムスタンプ比較によるスキップ
            last_synced = last_sync_times.get(current_id)
            
            # --force-reload オプションが指定されている場合は、スキップロジックを無視する
            if not self.force_reload:
                if last_synced and mtime_dt_utc:
                    # FTP更新日時 <= 最終同期日時 の場合、スキップ
                    if mtime_dt_utc <= last_synced:
                        self.stdout.write(self.style.NOTICE(
                            f"-> [スキップ] MID: {current_id} ({filename}) は更新されていません。"
                            f"(FTP最終更新: {mtime_dt_utc.strftime('%Y-%m-%d %H:%M:%S')} <= DB最終同期: {last_synced.strftime('%Y-%m-%d %H:%M:%S')})"
                        ))
                        continue # 次のファイルへ

            # 4. MIDごとに最新かつ優先度の高いファイル (FULL > DELTA) を選択
            if current_id not in mid_file_details and mtime_ts > 0.0:
                mid_file_details[current_id] = (filename, file_type, mtime_ts)
            elif mtime_ts > 0.0:
                existing_filename, existing_type, existing_ts = mid_file_details[current_id]
                if file_type == "FULL" and existing_type == "DELTA":
                    mid_file_details[current_id] = (filename, file_type, mtime_ts)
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
        """データベースのFTPステージングテーブルとMerchantSourceを空にする"""
        self.stdout.write(self.style.NOTICE("🧹 既存のFTPステージングデータとMerchantSourceをクリア中..."))
        
        if ProductFtpStaging.__name__.startswith("Mock"):
            self.stdout.write(self.style.WARNING("⚠️ モック環境のため、DBクリアはスキップされます。"))
            return

        with transaction.atomic():
            
            # 1. ProductFtpStaging (FTP製品ステージング)を削除
            product_count = ProductFtpStaging.objects.all().count()
            if product_count > 0:
                # TRUNCATEはPostgreSQL/MySQLでIDリセットを引き起こす可能性があるため、
                # 全件削除 (DELETE) を使用 (ただしTRUNCATEの方が高速)
                ProductFtpStaging.objects.all().delete()
                self.stdout.write(self.style.SUCCESS(f"✅ ProductFtpStaging テーブルから {product_count:,} 件のデータを削除しました。"))
            
            # 2. MerchantSource (マーチャント情報)を削除
            # NOTE: ここではProductテーブルはクリアしません。それはマージコマンドの責務です。
            
            # ms_count = MerchantSource.objects.all().count()
            # if ms_count > 0:
            #     MerchantSource.objects.all().delete() # 全クリアはせず、FTPソースのみを対象にするのが実務的だが、ここではフルロード戦略のため全クリアの可能性も考慮し、一旦対象外
            
            pass # MerchantSourceのクリアは、FTP/API統合前のマスタ構築時以外は通常行わない

        self.stdout.write(self.style.NOTICE("--- FTPステージングデータクリア完了 ---"))

    def _update_merchant_source(self, mid: str, merchant_name_from_csv_header: str, merchant_name_from_csv_data: str, file_mtime_ts: float):
        """MerchantSourceのマーチャント名と最終同期日時を更新し、キャッシュを更新する。"""
        if MerchantSource.__name__.startswith("Mock"): return

        # ヘッダー名 > CSVデータ名 > フォールバック名 の順で優先度を決定
        final_merchant_name = (
            merchant_name_from_csv_header or 
            merchant_name_from_csv_data or 
            f"MID: {mid}"
        )
        
        try:
            update_fields = ['last_synced_at']
            sync_dt_utc = datetime.fromtimestamp(file_mtime_ts, tz=timezone.utc).replace(microsecond=0)

            source_obj, created = MerchantSource.objects.get_or_create(
                merchant_id=mid,
                defaults={
                    'merchant_name': final_merchant_name,
                    'last_synced_at': sync_dt_utc,
                    'source': 'FTP'
                }
            )
            
            if not created:
                if source_obj.merchant_name != final_merchant_name:
                    source_obj.merchant_name = final_merchant_name
                    update_fields.append('merchant_name')
                
                source_obj.last_synced_at = sync_dt_utc 
                source_obj.save(update_fields=update_fields)
            
            self.stdout.write(
                f"-> MID {mid}: MerchantSourceを更新しました。名称: '{final_merchant_name}', 同期日時: {sync_dt_utc.strftime('%Y-%m-%d %H:%M:%S')}"
            )
            
            # ⭐️ キャッシュを更新 (この更新が ProductFtpStaging.manufacturer_name の置き換えに使われる)
            self.merchant_name_cache[mid] = final_merchant_name
            
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ MerchantSourceの更新中にエラーが発生しました (MID: {mid}): {e}"))

    def _accumulate_data(self, products_to_accumulate: List[ProductData], mid: str):
        """
        ProductDataのリストを受け取り、DB投入用リストに蓄積する。
        """
        if not products_to_accumulate: return
        
        merchant_official_name = self.merchant_name_cache.get(mid, f"MID: {mid}")
        
        for product_data in products_to_accumulate:
            
            product_dict = product_data._asdict()
            
            # 1. フィールド名をProductFtpStagingモデルに合わせてリネーム/マッピング
            product_dict['product_name'] = product_dict.pop('name')
            product_dict['manufacturer_id'] = product_dict.pop('mid') 
            product_dict['original_price'] = product_dict.pop('sale_price') 
            product_dict['sub_category_text'] = product_dict.pop('secondary_category_text')
            
            # 2. manufacturer_name と maker_name の役割分離 (ご要望の通り)
            # ProductFtpStaging.manufacturer_name には MerchantSourceの正式名称をマッピング
            product_dict['manufacturer_name'] = merchant_official_name 
            
            # ProductFtpStaging.maker_name には CSVのインデックス20番目の値をマッピング
            product_dict['maker_name'] = product_dict.pop('csv_maker_brand_name') 
            
            # 3. 追加フィールドの計算と挿入
            product_dict['main_category_name'] = self._get_top_level_category_name(
                product_dict['primary_category_text']
            )
            
            # 4. モデルに存在しないフィールドを明示的に削除 
            product_dict.pop('short_description', None) 
            product_dict.pop('product_instance', None) 
            
            self.all_products_to_save.append(product_dict)
            
        self.total_processed_upserted += len(products_to_accumulate)

    def _process_file_data(self, file_path: str, mid: str, file_type: str, initial_merchant_name: str, file_mtime_ts: float):
        """
        単一の.txtファイルを読み込み、データを抽出し、MerchantSourceを更新後、データを蓄積する。
        """
        self.stdout.write(f"-> MID {mid}: CSV解析とデータ抽出を開始...")

        products_to_save: List[ProductData] = []
        rows_processed = 0
        rows_skipped_cols = 0 
        rows_skipped_id = 0
        merchant_name_from_header = initial_merchant_name 
        merchant_name_from_data = "" 

        # 1. CSVファイルを読み込み、データを抽出
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            reader = csv.reader(f, delimiter='|', quotechar='"')
            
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
                    product_id = row[CSV_IDX_PRODUCT_ID].strip()
                    if not product_id: 
                        rows_skipped_id += 1
                        continue 
                    
                    price = self._parse_price(row[CSV_IDX_PRICE])
                    sale_price = self._parse_price(row[CSV_IDX_SALE_PRICE])
                    current_price = sale_price if sale_price > 0.0 else price
                    
                    csv_maker_brand_name = row[CSV_IDX_MANUFACTURER_NAME_CSV].strip() if len(row) > CSV_IDX_MANUFACTURER_NAME_CSV else ""
                    
                    # 1.2 CSVデータ行から MerchantSource の名称更新のための情報を取得 (最初の1件のみ)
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
                        short_description=row[CSV_IDX_SHORT_DESCRIPTION].strip()[:2048], # 一時保持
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

        # 2. MerchantSource の最終同期日時と名前を更新（先に実行し、キャッシュを確定させる）
        self._update_merchant_source(mid, merchant_name_from_header, merchant_name_from_data, file_mtime_ts) 

        # 3. データをグローバルリストに蓄積（更新されたキャッシュから正式名称を取得）
        self._accumulate_data(products_to_save, mid)
        
        self.processed_files.append({
            'id': mid, 'type': file_type, 'name': merchant_name_from_header, 
            'count': len(products_to_save), 'total_rows': rows_processed
        })
        
        self.stdout.write(self.style.NOTICE(
            f"-> MID {mid}: 総行数 {rows_processed:,} 件。"
            f"累積蓄積件数 {len(products_to_save):,} 件。"
        ))
        self.stdout.write(self.style.SUCCESS(f"✅ MID {mid}: 解析完了。"))


    def _perform_final_bulk_upsert(self):
        """全てのデータを集計し、ProductFtpStagingテーブルへ一括で投入/更新する"""
        self.stdout.write(self.style.NOTICE("\n--- 4. ProductFtpStaging への一括投入フェーズを開始 ---"))
        
        total_products_count = len(self.all_products_to_save)
        if not total_products_count:
            self.stdout.write(self.style.WARNING("⚠️ 処理対象の製品データがないため、DB投入をスキップします。"))
            return

        if ProductFtpStaging.__name__.startswith("Mock"):
            self.stdout.write(self.style.WARNING("⚠️ モック環境のため、DB投入はスキップされます。"))
            return

        with transaction.atomic():
            
            self.stdout.write("-> PrimaryCategory/ProductCategory の処理はマージコマンドへ移譲されました。")

            # B. ProductFtpStaging の一括投入
            self.stdout.write(f"-> ProductFtpStaging: {total_products_count:,} 件の製品データを投入...")
            
            # ProductFtpStaging モデルのインスタンスリストを作成
            products_to_create = [
                ProductFtpStaging(
                    product_id=p['product_id'],
                    product_name=p['product_name'], 
                    sku=p['sku'],
                    
                    manufacturer_name=p['manufacturer_name'], # MerchantSourceの正式名称
                    maker_name=p['maker_name'], # CSVインデックス20番目の値
                    manufacturer_id=p['manufacturer_id'], 
                    
                    price=p['price'],
                    original_price=p['original_price'], 
                    description=p['description'],
                    
                    product_url=p['product_url'],
                    image_url=p['image_url'],
                    
                    primary_category_text=p['primary_category_text'], 
                    main_category_name=p['main_category_name'],
                    sub_category_text=p['sub_category_text'], 
                    
                    # 他のフィールド (currency, coupon_code, keywords, dates) は辞書にデータがない場合、
                    # モデルのデフォルト値またはNULLが適用される
                ) for p in self.all_products_to_save
            ]

            # 💡 ProductFtpStagingのバルク挿入 (batch_size=5000, ignore_conflicts=True)
            created_count = ProductFtpStaging.objects.bulk_create(
                products_to_create, 
                batch_size=CHUNK_SIZE, 
                ignore_conflicts=True 
            )
            
            self.stdout.write(self.style.SUCCESS(f"✅ ProductFtpStaging 投入完了。新規作成 {len(created_count):,} 件。"))
                
            self.stdout.write(f"--- ProductFtpStaging への一括投入終了。合計処理数: {total_products_count:,} 件 ---")


    # ----------------------------------------------------------------------
    # メイン処理（handle）
    # ----------------------------------------------------------------------

    def handle(self, *args, available_mids: Set[str] = None, **options):
        
        self.force_reload = options.get('force_reload', False)
        
        # 1. 既存データ (ProductFtpStaging) をクリア
        self._clear_existing_data()
        
        # 2. MerchantSourceキャッシュを再ロード
        # MerchantSourceは通常、API/FTP統合の初期化時のみクリアし、ここでは既存の正式名称をロードする
        self._load_merchant_name_cache() 
        
        if self.force_reload:
            self.stdout.write(self.style.WARNING("⚠️ --force-reload オプションが指定されたため、最終同期日時を無視し全ファイルを処理します。"))
        
        self.report_results.clear()
        
        try:
            # ----------------------------------------------------------------------
            # 1. ファイルリストの取得と最終同期日時の取得
            # ----------------------------------------------------------------------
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

            # ----------------------------------------------------------------------
            # 2. ダウンロードと処理フェーズ
            # ----------------------------------------------------------------------
            self.stdout.write(self.style.NOTICE("\n--- 2. ダウンロードと処理フェーズを開始 ---"))

            MAX_RETRIES = 3 
            
            for mid, filename, file_type, file_mtime_ts in target_files:
                merchant_name_placeholder = self.merchant_name_cache.get(mid, f"MID: {mid}")

                if mid in HUGE_MERCHANT_MIDS and file_type == "FULL":
                    self.stdout.write(self.style.WARNING(f"\n[スキップ] MID: {mid} は巨大ファイル設定のためスキップされました。"))
                    self.report_results.append({
                        'id': mid, 'type': file_type, 'status': '❌ 巨大ファイルスキップ',
                        'name': merchant_name_placeholder, 'count': 0
                    })
                    continue
                
                size_formatted = "N/A" 
                self.stdout.write(self.style.NOTICE(
                    f"\n[処理開始] MID: {mid}, ファイル: {filename} ({size_formatted})"
                ))

                local_file_path_gz = f"/tmp/{filename}"
                local_file_path_txt = local_file_path_gz.replace(".gz", "")
                
                is_successful_download = False
                is_successful_process = False
                last_error: Optional[Exception] = None
                ftp_client: Optional[ftplib.FTP] = None
                
                for attempt in range(MAX_RETRIES):
                    try:
                        ftp_client = self._get_ftp_client() 
                        if not ftp_client: break
                        
                        self.stdout.write(f"-> MID {mid}: ファイルのダウンロードを開始 (試行 {attempt + 1}/{MAX_RETRIES})...")

                        with open(local_file_path_gz, 'wb') as local_file:
                            ftp_client.retrbinary(f'RETR {filename}', local_file.write)
                        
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
                        # 3. CSVの解析、MerchantSourceの更新、データの蓄積
                        self._process_file_data(
                            local_file_path_txt, mid, file_type, merchant_name_placeholder, file_mtime_ts
                        )
                        is_successful_process = True
                    except Exception as e:
                        last_error = e
                        self.stderr.write(self.style.ERROR(f"❌ MID {mid}: CSV処理中にエラーが発生しました: {type(e).__name__} - {e}"))

                if os.path.exists(local_file_path_gz): os.remove(local_file_path_gz)
                if os.path.exists(local_file_path_txt): os.remove(local_file_path_txt)
                self.stdout.write("-> 一時ファイルのクリーンアップ完了。")
                
                if not is_successful_download or not is_successful_process:
                    status = f"❌ ダウンロード失敗: {type(last_error).__name__}" if not is_successful_download else f"❌ CSV処理失敗: {type(last_error).__name__}"
                    self.report_results.append({
                        'id': mid, 'type': file_type, 'status': status,
                        'name': merchant_name_placeholder, 'count': 0
                    })
                elif not self.processed_files or self.processed_files[-1]['id'] != mid:
                    # 既に_process_file_dataでレポートが追加されているため、ここは通過しないはずだが、念のため。
                    self.report_results.append({
                        'id': mid, 'type': file_type, 'status': '✅ 成功',
                        'name': self.merchant_name_cache.get(mid, merchant_name_placeholder), 
                        'count': self.total_processed_upserted # 正確にはファイルごとの件数
                    })
            
            # ----------------------------------------------------------------------
            # 3. データベース一括投入フェーズ
            # ----------------------------------------------------------------------
            self._perform_final_bulk_upsert()


            # ----------------------------------------------------------------------
            # 4. 最終レポート
            # ----------------------------------------------------------------------
            self.stdout.write(self.style.NOTICE("\n--- 5. 最終処理レポート ---"))
            
            self.stdout.write(f"ProductFtpStaging への合計製品蓄積数: {len(self.all_products_to_save):,} 件")
            
            for data in self.processed_files:
                status = '✅ 成功' # process_file_dataの成功のみを反映
                self.stdout.write(f"- MID {data['id']} ({data['name']}): {self.style.SUCCESS(status)} (処理行数: {data['total_rows']:,}, 蓄積件数: {data['count']:,})")

            self.stdout.write("\n--- FTPステージング処理を終了します ---")

        except Exception as e:
            self.stderr.write(self.style.ERROR(f"\nFATAL: 処理中に致命的なエラーが発生しました: {type(e).__name__} - {e}"))