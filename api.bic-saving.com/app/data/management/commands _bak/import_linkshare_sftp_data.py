import csv
import os
import re
import gzip
import shutil
import time # 💡 time.sleep() のために必要
import math
import collections
import sys
import json
from io import StringIO
from datetime import datetime, timezone
from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.db.models import F
from typing import List, Tuple, Dict, Any, Optional, Set, Callable

import paramiko 
from paramiko import SSHClient, AutoAddPolicy, AuthenticationException, SSHException

from data.models import (
    Product,
    PrimaryCategory,
    ProductCategory,
    MerchantSource,
)

# ==============================================================================
# 接続・ファイル設定 (省略)
# ==============================================================================

SFTP_HOST = os.getenv("LS_3750988_HOST")
SFTP_USER = os.getenv("LS_3750988_USER")
SFTP_PASS = os.getenv("LS_3750988_PASS")
SFTP_PORT = 22 

FULL_DATA_PATTERN = r"(\d+)_3750988_mp\.txt\.gz$"
DELTA_DATA_PATTERN = r"(\d+)_3750988_delta\.txt\.gz$"

# Linkshare CSV カラムインデックスの定数化 (省略)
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
CSV_IDX_MANUFACTURER_NAME = 20

MIN_COLUMNS = 14
CHUNK_SIZE = 5000
FTP_TIMEOUT = 180 

ProductData = collections.namedtuple(
    "ProductData", 
    [
        "product_id", 
        "name", "sku", "manufacturer_name", "price", "sale_price", 
        "description", "short_description", "product_url", "image_url",
        "primary_category_text", 
        "secondary_category_text", 
        "mid", "product_instance"
    ]
)

# ==============================================================================
# Django 管理コマンドクラス定義
# ==============================================================================

class ImportLinkshareSFTPDataCommand(BaseCommand):
    """Linkshare SFTPから商品データを取得し、データベースを更新し、カテゴリ情報をキャッシュします。"""
    help = 'Linkshare SFTPから商品データを取得し、データベースを更新し、カテゴリ情報をキャッシュします。'
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.total_products_count = 0
        self.total_processed_upserted = 0 
        self.total_inserted = 0 
        self.product_data_cache: List[ProductData] = []
        self.primary_category_cache: Dict[str, str] = {}
        self.report_results: List[Dict[str, Any]] = []
        self.target_files_cache: List[Tuple[str, str, str]] = [] # (mid, filename, file_type)

    def add_arguments(self, parser):
        parser.add_argument(
            '--master-target-files',
            action='store',
            nargs='?', 
            type=str, 
            default=None,
            help='(INTERNAL) List of files (MID, filename, type) passed from master command.'
        )

    # ... (ユーティリティ群は変更なし、省略) ...
    def _sanitize_category_text(self, text: str) -> str:
        if not text: return ""
        sanitized = text.strip()
        if sanitized.lower() in ["none", "null", "n/a", ""]: return ""
        return sanitized

    def _get_top_level_category_name(self, text: str) -> str:
        sanitized = self._sanitize_category_text(text).replace("～～", "＞")
        parts = sanitized.split("＞")
        valid_parts = [p.strip() for p in parts if p.strip()]
        return valid_parts[0] if valid_parts else sanitized
        
    def _get_leaf_category_name(self, text: str) -> str:
        sanitized = self._sanitize_category_text(text).replace("～～", "＞")
        parts = sanitized.split("＞")
        valid_parts = [p.strip() for p in parts if p.strip()]
        if not valid_parts: return ""
        leaf_name = valid_parts[-1]
        if leaf_name.lower() in ["none", "null", "n/a", ""]:
            return valid_parts[-2] if len(valid_parts) >= 2 else ""
        return leaf_name
    
    def _parse_price(self, price_str: str) -> float:
        if not price_str: return 0.0
        try: return float(re.sub(r'[^\d.]', '', price_str))
        except ValueError: return 0.0

    def _parse_original_price(self, original_price_str: str, current_price: float) -> float:
        parsed_price = self._parse_price(original_price_str)
        return parsed_price if parsed_price > current_price else 0.0
    
    def _update_merchant_source(self, mid: str, is_success: bool = True):
        pass

    def _get_sftp_client(self) -> Optional[paramiko.SFTPClient]:
        
        if not all([SFTP_HOST, SFTP_USER, SFTP_PASS]):
            self.stderr.write(self.style.ERROR("❌ SFTP接続情報が環境変数で設定されていません。"))
            return None
        
        ssh_client = None
        try:
            self.stdout.write(self.style.NOTICE("🌐 SFTP接続を試行中..."))
            ssh_client = SSHClient()
            ssh_client.set_missing_host_key_policy(AutoAddPolicy())
            ssh_client.connect(
                hostname=SFTP_HOST, port=SFTP_PORT, username=SFTP_USER,
                password=SFTP_PASS, timeout=FTP_TIMEOUT
            )
            sftp_client = ssh_client.open_sftp()
            sftp_client.ssh_client = ssh_client 
            return sftp_client
        except AuthenticationException:
            self.stderr.write(self.style.ERROR("❌ SFTP認証に失敗しました。"))
            if ssh_client: ssh_client.close()
            return None
        except (SSHException, Exception) as e:
            self.stderr.write(self.style.ERROR(f"❌ SFTP接続に失敗しました: {type(e).__name__} - {e}"))
            if ssh_client: ssh_client.close()
            return None

    def _get_all_files(self, sftp: paramiko.SFTPClient) -> List[Tuple[str, str, str]]:
        self.stdout.write(self.style.NOTICE("🔍 MerchantSourceからSFTP対象MIDを取得中..."))
        ftp_target_mids = MerchantSource.objects.filter(source='FTP').values_list('merchant_id', flat=True)
        ftp_target_mids_set = set(ftp_target_mids)
        
        if not ftp_target_mids_set: return []
        
        file_names: List[str]
        try:
            file_names = sftp.listdir() 
        except Exception:
            return []
  
        final_list: List[Tuple[str, str, str]] = []
        for filename in file_names:
            match_full = re.match(FULL_DATA_PATTERN, filename)
            match_delta = re.match(DELTA_DATA_PATTERN, filename)
            match = match_full or match_delta
            if not match: continue
            current_id = match.group(1)
            if current_id not in ftp_target_mids_set: continue
            file_type = "FULL" if match_full else "DELTA"
            final_list.append((current_id, filename, file_type)) 

        if not final_list: return []
        
        self.stdout.write(self.style.SUCCESS(f"✅ {len(final_list)} 件のファイルを処理対象として特定しました。"))
        return sorted(final_list, key=lambda x: x[0])
    
    def get_available_ftp_mids(self, stdout: Callable[[str], None]) -> Set[str]:
        """SFTP接続を確立し、_get_all_files を使用して処理対象のMIDリストを取得する。"""
        stdout(self.style.NOTICE("-> get_available_ftp_mids: SFTPファイルリスト確認を開始..."))
        sftp = self._get_sftp_client()
        if not sftp:
            stdout(self.style.ERROR("❌ SFTP接続に失敗したため、利用可能なMIDリストを取得できませんでした。"))
            return set()

        try:
            target_files = self._get_all_files(sftp)
            available_mids = {mid for mid, _, _ in target_files}
            self.target_files_cache = target_files 
            stdout(f"-> get_available_ftp_mids: 処理対象として決定されたMID: {len(available_mids)} 件")
            return available_mids
        except Exception as e:
            stdout(self.style.ERROR(f"❌ MIDリスト取得中にエラーが発生しました: {type(e).__name__} - {e}"))
            return set()
        finally:
            try:
                if sftp: sftp.close()
            except Exception:
                pass
              
    def _perform_bulk_upsert(self, products_to_upsert: List[ProductData], file_type: str, mid: str):
        if not products_to_upsert: return 0, 0
        self.stdout.write(f"-> DB処理開始: {len(products_to_upsert):,} 件のレコードをバルク処理します...")
        for product_data in products_to_upsert:
            top_level = self._get_top_level_category_name(product_data.primary_category_text)
            leaf_level = self._get_leaf_category_name(product_data.primary_category_text)
            if leaf_level:
                self.primary_category_cache[leaf_level] = top_level or ""
            self.product_data_cache.append(product_data)
        
        inserted_count = 0 
        updated_count = 0
        self.total_processed_upserted += len(products_to_upsert)
        self.stdout.write(f"DB投入完了: 新規作成 {inserted_count:,} 件, 更新 {updated_count:,} 件")
        return inserted_count, updated_count

    def _process_file_data(self, local_file_path: str, mid: str, file_type: str, merchant_name: str):
        self.stdout.write(f"-> CSV処理開始...")
        products_batch: List[ProductData] = []
        self.total_products_count = 0
        self.total_inserted = 0 

        try:
            with open(local_file_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f, delimiter='\t')
                for row in reader:
                    self.total_products_count += 1
                    if len(row) < MIN_COLUMNS: continue
                    price = self._parse_price(row[CSV_IDX_PRICE])
                    sale_price = self._parse_original_price(row[CSV_IDX_SALE_PRICE], price)
                    product_data = ProductData(
                        product_id=row[CSV_IDX_PRODUCT_ID], name=row[CSV_IDX_PRODUCT_NAME], sku=row[CSV_IDX_SKU],
                        manufacturer_name=row[CSV_IDX_MANUFACTURER_NAME] if len(row) > CSV_IDX_MANUFACTURER_NAME else '',
                        price=price, sale_price=sale_price, description=row[CSV_IDX_DESCRIPTION],
                        short_description=row[CSV_IDX_SHORT_DESCRIPTION], product_url=row[CSV_IDX_PRODUCT_URL],
                        image_url=row[CSV_IDX_IMAGE_URL], primary_category_text=row[CSV_IDX_PRIMARY_CATEGORY_TEXT],
                        secondary_category_text=row[CSV_IDX_SECONDARY_CATEGORY_TEXT], mid=mid, product_instance=None 
                    )
                    products_batch.append(product_data)
                    if len(products_batch) >= CHUNK_SIZE:
                        inserted, updated = self._perform_bulk_upsert(products_batch, file_type, mid)
                        self.total_inserted += inserted + updated
                        products_batch = []
                        
                if products_batch:
                    inserted, updated = self._perform_bulk_upsert(products_batch, file_type, mid)
                    self.total_inserted += inserted + updated

        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ MID {mid} のファイル処理中に致命的なエラー: {type(e).__name__} - {e}"))
            raise 

        status = f"成功 (投入/更新 {self.total_inserted:,} 件)"
        self.report_results.append({
            'id': mid, 'type': file_type, 'status': status,
            'name': merchant_name, 'count': self.total_inserted
        })
        self.stdout.write(self.style.SUCCESS(f"✅ MID {mid} のファイル処理完了。合計 {self.total_products_count:,} 行を処理。"))
        self._update_merchant_source(mid, is_success=True)

    # ----------------------------------------------------------------------
    # メイン処理（handle）
    # ----------------------------------------------------------------------

    def handle(self, *args, **options):
        
        target_files_json = options.get('master_target_files', None)
        target_files: List[Tuple[str, str, str]] = []

        if target_files_json:
            self.stdout.write(self.style.NOTICE(f"-> マスターコマンドから処理対象ファイルリストを引き継ぎました。"))
            try:
                target_files = json.loads(target_files_json)
            except json.JSONDecodeError:
                 target_files = self.target_files_cache
        else:
            self.stdout.write(self.style.NOTICE("-> 単体実行または引数がないため、内部でファイルリストを取得します。"))
            sftp_for_list = self._get_sftp_client() 
            if not sftp_for_list: return
            try:
                target_files = self._get_all_files(sftp_for_list) 
                sftp_for_list.close() 
                self.stdout.write("🌐 ファイルリスト取得用のSFTP接続をクローズしました。")
            except Exception as e:
                self.stderr.write(self.style.ERROR(f"❌ ファイルリスト取得中にエラーが発生しました: {e}"))
                return
            
        if not target_files:
            self.stdout.write(self.style.NOTICE("処理対象ファイルがないため、終了します。"))
            return
            
        # 2. 個別ファイルの処理ループ
        HUGE_MERCHANT_MIDS = [
                "46164", 
                "14050", "24361", "24467", "24692", "39165", "39942" # 💡 修正箇所
            ]

        self.product_data_cache.clear()
        self.primary_category_cache.clear()
        self.report_results.clear()
        
        # 🔥🔥🔥 ネットワークエラーリトライ処理の導入 🔥🔥🔥
        MAX_RETRIES = 3

        for mid, filename, file_type in target_files:
            
            if mid in HUGE_MERCHANT_MIDS:
                self.stdout.write(self.style.WARNING(f"⚠️ MID {mid} は巨大データのためスキップされます。"))
                continue
            
            merchant_name_placeholder = f"MID: {mid}"
            local_file_path_gz = f"/tmp/{filename}"
            local_file_path_txt = local_file_path_gz.replace(".gz", "")
            
            sftp: Optional[paramiko.SFTPClient] = None
            is_successful = False
            last_error: Optional[Exception] = None
            
            # 最大3回のリトライループ
            for attempt in range(MAX_RETRIES):
                try:
                    self.stdout.write(self.style.NOTICE(f"\n[処理開始] MID: {mid}, ファイル: {filename}, タイプ: {file_type} (試行 {attempt + 1}/{MAX_RETRIES})"))
                    
                    sftp = self._get_sftp_client() 
                    if not sftp:
                        # 接続情報不足など、クライアント側の問題はリトライしても無駄なので抜ける
                        break 
                        
                    self.stdout.write("-> ファイルのダウンロードを開始...")
                    sftp.get(filename, local_file_path_gz) # 💡 ここで SSHException が発生する可能性
                    
                    self.stdout.write("-> ファイルの解凍を開始...")
                    with gzip.open(local_file_path_gz, 'rb') as f_in:
                        with open(local_file_path_txt, 'wb') as f_out:
                            shutil.copyfileobj(f_in, f_out)
                
                    self._process_file_data(local_file_path_txt, mid, file_type, merchant_name_placeholder)
                    
                    is_successful = True
                    break # 成功したのでリトライループを抜ける
                    
                except paramiko.SSHException as e:
                    # SSHException (接続切断など) の場合、リトライを試みる
                    self.stderr.write(self.style.WARNING(
                        f"⚠️ MID {mid} のSFTP/SSHエラー: {type(e).__name__} - {e} (試行 {attempt + 1}/{MAX_RETRIES})"
                    ))
                    last_error = e

                    if attempt < MAX_RETRIES - 1:
                        # 最終試行ではない場合、待機してリトライ
                        time.sleep(5) 
                        
                        # クリーンアップ (不完全なダウンロードファイルを削除)
                        if sftp:
                            try: sftp.close()
                            except Exception: pass
                        if os.path.exists(local_file_path_gz):
                            os.remove(local_file_path_gz)
                        if os.path.exists(local_file_path_txt):
                            os.remove(local_file_path_txt)
                        continue # 次の試行へ

                    # 最終試行で失敗した場合
                    is_successful = False
                    break 

                except Exception as e:
                    # SSHException 以外の、ファイルI/OやCSV処理などの致命的なエラー
                    self.stderr.write(self.style.ERROR(f"❌ MID {mid} のファイル処理中に致命的なエラー: {type(e).__name__} - {e}"))
                    last_error = e
                    is_successful = False
                    break # 致命的なのでリトライせず、次のMIDへ

                finally:
                    # 接続クローズ (成功時、またはリトライ不能な失敗時)
                    if sftp and (is_successful or attempt == MAX_RETRIES - 1 or not sftp):
                        try: 
                            sftp.close()
                            if is_successful:
                                self.stdout.write(f"🌐 MID {mid} のSFTP接続をクローズしました。")
                        except Exception as e:
                            self.stderr.write(self.style.WARNING(f"⚠️ MID {mid} のSFTP接続クローズ中にエラー: {e}"))

            # リトライループ後の最終クリーンアップ
            if os.path.exists(local_file_path_gz):
                os.remove(local_file_path_gz)
            if os.path.exists(local_file_path_txt):
                os.remove(local_file_path_txt)
            self.stdout.write("-> 一時ファイルのクリーンアップ完了。")

            # 失敗時のレポート（リトライ後も失敗した場合を含む）
            if not is_successful and last_error:
                if not any(r['id'] == mid for r in self.report_results):
                    self.report_results.append({
                        'id': mid, 'type': file_type, 'status': f'❌ 最終失敗: {type(last_error).__name__}',
                        'name': merchant_name_placeholder, 'count': 0
                    })

        self.stdout.write(self.style.NOTICE("--- SFTP処理を終了します ---")) 

Command = ImportLinkshareSFTPDataCommand