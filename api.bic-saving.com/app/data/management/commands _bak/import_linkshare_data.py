import csv
import os
import re
import gzip
import shutil
import time
import ftplib
import math
import collections
import sys
from io import StringIO

from datetime import datetime, timezone
from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.db.models import F
from typing import List, Tuple, Dict, Any, Optional, Set, Callable

# カテゴリはPrimaryCategoryに統一されています
from data.models import (
    Product,
    PrimaryCategory,
    ProductCategory,
    MerchantSource,
)

# ==============================================================================
# 接続・ファイル設定
# ==============================================================================

# 環境変数からFTP接続情報を取得
FTP_HOST = os.getenv("LS_3750988_HOST")
FTP_USER = os.getenv("LS_3750988_USER")
FTP_PASS = os.getenv("LS_3750988_PASS")
FTP_PORT = 21

# ファイル名パターンをフルとデルタで定義
FULL_DATA_PATTERN = r"(\d+)_3750988_mp\.txt\.gz$"
DELTA_DATA_PATTERN = r"(\d+)_3750988_delta\.txt\.gz$"

# Linkshare CSV カラムインデックスの定数化 (保守性向上)
# Linkshareのデフォルトファイル仕様に基づく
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

# その他の定数
MIN_COLUMNS = 14 # Linkshareで必須な最低限のカラム数 (Sale Priceまで)
MAX_COLUMNS_SUPPORTED = 35
CHUNK_SIZE = 5000
TIME_BUFFER_SECONDS = 10
FTP_TIMEOUT = 180 # 接続・データ転送のタイムアウトを固定

# ProductData NamedTuple (マスターコマンドでのリレーション作成時に使用)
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

class Command(BaseCommand):
    help = 'Linkshare FTPから商品データを取得し、データベースを更新し、カテゴリ情報をキャッシュします。'
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.total_products_count = 0
        self.total_processed_upserted = 0 # 処理された（投入/更新）レコードの総数
        self.total_inserted = 0 # 新規作成されたレコードの総数
        
        self.product_data_cache: List[ProductData] = []
        self.primary_category_cache: Dict[str, str] = {}
        self.report_results: List[Dict[str, Any]] = []
        # 💡 追加: get_available_ftp_mids で取得したファイルリストをキャッシュする
        self.target_files_cache: List[Tuple[str, str, str]] = []

    # ----------------------------------------------------------------------
    # FTPおよびDB操作のユーティリティ群
    # ----------------------------------------------------------------------

    def _sanitize_category_text(self, text: str) -> str:
        """カテゴリテキストから無効な文字列 ('none', 'null', 'n/a'など) をクリーンアップする。"""
        if not text:
            return ""
        
        sanitized = text.strip()
        # 不正な文字列のチェック
        if sanitized.lower() in ["none", "null", "n/a", ""]:
            return ""
        return sanitized

    def _get_top_level_category_name(self, text: str) -> str:
        """カテゴリパスを分割し、階層の最上位（ルート）ノードを取得する。
            このLinkshareフィードでは主カテゴリは単一ワードのため、そのまま返すことがほとんど。"""
        sanitized = self._sanitize_category_text(text)
        if not sanitized:
            return ""
        
        # 複数のセパレーターに対応するための統一処理
        sanitized = sanitized.replace("～～", "＞")
        
        parts = sanitized.split("＞")
        
        # 空要素やスペースのみの要素を除外
        valid_parts = [p.strip() for p in parts if p.strip()]

        # 階層があれば最初の要素を、なければ入力そのままを返す (単一ワード対応)
        return valid_parts[0] if valid_parts else sanitized
        
    def _get_leaf_category_name(self, text: str) -> str:
        """カテゴリパスを '～～' または '＞' で分割し、末端のカテゴリ名を取得。
            このLinkshareフィードでは主カテゴリは単一ワードのため、そのまま返すことがほとんど。"""
        sanitized = self._sanitize_category_text(text)
        if not sanitized:
            return ""

        # 複数のセパレーターに対応するための統一処理
        sanitized = sanitized.replace("～～", "＞")
        
        # '＞' で分割し、末端のカテゴリ名（リーフノード）を取得
        parts = sanitized.split("＞")
        
        # 空要素やスペースのみの要素を除外
        valid_parts = [p.strip() for p in parts if p.strip()]

        if not valid_parts:
            return ""

        leaf_name = valid_parts[-1]
        
        # 末尾の要素が不正値の場合の処理
        if leaf_name.lower() in ["none", "null", "n/a", ""]:
            # リーフノードが空の場合は、前の有効なノードを返す
            return valid_parts[-2] if len(valid_parts) >= 2 else ""

        return leaf_name
    
    def _get_ftp_connection(self) -> Optional[ftplib.FTP]:
        """FTP接続を確立し、オブジェクトを返す"""
        if not all([FTP_HOST, FTP_USER, FTP_PASS]):
            self.stderr.write(
                self.style.ERROR("❌ FTP接続情報が環境変数で設定されていません。")
            )
            return None
        
        try:
            self.stdout.write(self.style.NOTICE("🌐 FTP接続を試行中..."))
            ftp = ftplib.FTP(timeout=FTP_TIMEOUT)
            ftp.connect(FTP_HOST, FTP_PORT)
            ftp.login(FTP_USER, FTP_PASS)
            ftp.set_pasv(True)
            return ftp
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ FTP接続に失敗しました: {e}"))
            return None
            
    def _get_latest_db_timestamp(self) -> Optional[float]:
        """最後に更新されたProductレコードのupdated_at (UNIXタイムスタンプ) を取得する"""
        try:
            latest_product = Product.objects.order_by('-updated_at').first()
            if latest_product and latest_product.updated_at:
                return latest_product.updated_at.timestamp()
            return None
        except Exception:
            return None
    
    def _get_all_files(self, ftp) -> List[Tuple[str, str, str]]:
        """FTP上のファイル一覧から、MerchantSourceでFTPに設定されているMIDのFULL/DELTAファイルを抽出し、処理要否を判断する。"""
        self.stdout.write(self.style.NOTICE("🔍 MerchantSourceからFTP対象MIDを取得中..."))

        ftp_target_mids = MerchantSource.objects.filter(
            source='FTP'
        ).values_list('merchant_id', flat=True)
        
        ftp_target_mids_set = set(ftp_target_mids)

        if not ftp_target_mids_set:
            self.stdout.write(self.style.WARNING("⚠️ MerchantSourceでsource='FTP'のMIDが見つかりませんでした。処理をスキップします。"))
            return []

        self.stdout.write(f"-> MerchantSourceでFTP処理対象のMID: {len(ftp_target_mids_set):,} 件")
        
        latest_db_ts = self._get_latest_db_timestamp()
        
        db_dt_str = "N/A"
        if latest_db_ts is not None:
            db_dt_str = datetime.fromtimestamp(latest_db_ts, tz=timezone.utc).strftime(
                "%Y-%m-%d %H:%M:%S (DB)"
            )
            self.stdout.write(f"-> DBの最終更新日時: {db_dt_str}")

        # ⚠️ 修正: gettimeout/settimeout の動的な変更を削除
        file_names: List[str]
        try:
            # 接続時に設定されたタイムアウト (FTP_TIMEOUT) を使用してnlst()を実行
            file_names = ftp.nlst() 
        except ftplib.all_errors as e:
            self.stderr.write(self.style.ERROR(f"❌ FTPファイルリスト (nlst) 取得中にエラーまたはタイムアウトが発生しました: {e}"))
            return []
        
        mid_file_details: Dict[str, Tuple[str, str, float]] = {}
        overall_latest_file_ts = 0.0

        for filename in file_names:
            match_full = re.match(FULL_DATA_PATTERN, filename)
            match_delta = re.match(DELTA_DATA_PATTERN, filename)
            match = match_full or match_delta
            
            if not match:
                continue

            current_id = match.group(1)
            
            if current_id not in ftp_target_mids_set:
                continue

            file_type = "FULL" if match_full else "DELTA"

            try:
                # MDTMコマンドでファイルのタイムスタンプを取得
                response = ftp.voidcmd(f"MDTM {filename}")
                mtime_str = response.split()[1].strip()
                mtime_dt_naive = datetime.strptime(mtime_str, "%Y%m%d%H%M%S")
                mtime_dt_utc = mtime_dt_naive.replace(tzinfo=timezone.utc)
                mtime_ts = math.floor(mtime_dt_utc.timestamp())
            except Exception:
                mtime_ts = 0.0

            if mtime_ts > overall_latest_file_ts:
                overall_latest_file_ts = mtime_ts
            
            is_newer = True
            if latest_db_ts is not None and mtime_ts > 0.0:
                if latest_db_ts + TIME_BUFFER_SECONDS >= mtime_ts:
                    is_newer = False
            
            if not is_newer:
                continue

            # MIDごとに最新かつ優先度の高いファイル (FULL > DELTA) を選択
            if current_id not in mid_file_details:
                mid_file_details[current_id] = (filename, file_type, mtime_ts)
            else:
                existing_filename, existing_type, existing_ts = mid_file_details[current_id]
                
                # 新しいファイルがFULLかつ既存がDELTAの場合、FULLを優先
                if file_type == "FULL" and existing_type == "DELTA":
                    mid_file_details[current_id] = (filename, file_type, mtime_ts)
                # ファイルタイプが同じ場合、新しいタイムスタンプを優先
                elif file_type == existing_type and mtime_ts > existing_ts:
                    mid_file_details[current_id] = (filename, file_type, mtime_ts)


        final_list = [(mid, details[0], details[1]) for mid, details in mid_file_details.items()]

        if overall_latest_file_ts > 0.0:
            ftp_dt_str = datetime.fromtimestamp(overall_latest_file_ts, tz=timezone.utc).strftime(
                "%Y-%m-%d %H:%M:%S (FTP)"
            )
            self.stdout.write(f"-> FTP上の最新ファイルの日時: {ftp_dt_str}")

        if not final_list:
            if latest_db_ts is not None and overall_latest_file_ts > 0.0 and latest_db_ts + TIME_BUFFER_SECONDS >= overall_latest_file_ts:
                self.stdout.write(self.style.WARNING(
                    f"\n👌 FTPの最新ファイルがDBの最終更新日時 ({db_dt_str}) 以前 ({TIME_BUFFER_SECONDS}秒のバッファ内) なので,"
                    f"処理をスキップします。"
                ))
            else:
                self.stdout.write(self.style.WARNING("⚠️ FTP上で処理可能なファイルが見つかりませんでした。"))
            return []
        
        self.stdout.write(self.style.SUCCESS(
            f"\n✅ DBの最終更新日時より新しい {len(final_list)} 件のファイルを処理対象として特定しました。"
        ))
        return sorted(final_list, key=lambda x: x[0])
    
    # 🔥🔥🔥 マスター同期コマンドが呼び出すための必須メソッド 🔥🔥🔥
    def get_available_ftp_mids(self, stdout: Callable[[str], None]) -> Set[str]:
        """
        FTP接続を確立し、_get_all_files を使用して処理対象のMIDリストを取得する。
        取得したファイルリストをキャッシュに格納する。
        """
        stdout(self.style.NOTICE("-> get_available_ftp_mids: FTPファイルリスト確認を開始..."))
        
        ftp = self._get_ftp_connection()
        if not ftp:
            stdout(self.style.ERROR("❌ FTP接続に失敗したため、利用可能なMIDリストを取得できませんでした。"))
            return set()

        try:
            # _get_all_files は (mid, filename, file_type) のリストを返す
            target_files = self._get_all_files(ftp)
            # マスターコマンドが処理対象MIDをフィルタリングするために、MIDのセットのみを返す
            available_mids = {mid for mid, _, _ in target_files}
            
            # 💡 修正: 取得したファイルリストをキャッシュする
            self.target_files_cache = target_files 
            
            stdout(f"-> get_available_ftp_mids: 処理対象として決定されたMID: {len(available_mids)} 件")
            
            return available_mids
        except Exception as e:
            stdout(self.style.ERROR(f"❌ MIDリスト取得中にエラーが発生しました: {type(e).__name__} - {e}"))
            return set()
        finally:
            try:
                ftp.quit()
            except Exception:
                pass


    # ----------------------------------------------------------------------
    # データ処理およびバルク操作
    # ----------------------------------------------------------------------

    def _update_merchant_source(self, mid: str, merchant_name: str):
        """MerchantSourceのマーチャント名と最終同期日時を更新する。"""
        try:
            # nameフィールドが空でない場合のみ更新
            update_fields = ['last_synced_at']
            if merchant_name and merchant_name != f"MID: {mid}":
                update_fields.append('merchant_name')
                
            source_obj = MerchantSource.objects.get(merchant_id=mid)
            source_obj.merchant_name = merchant_name if 'merchant_name' in update_fields else source_obj.merchant_name
            source_obj.last_synced_at = datetime.now(timezone.utc)
            source_obj.save(update_fields=update_fields)
        except MerchantSource.DoesNotExist:
            self.stderr.write(f"⚠️ MID {mid} はMerchantSourceに存在しません。インポート処理後に投入されたMIDの可能性があります。")
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ MerchantSourceの更新中にエラーが発生しました (MID: {mid}): {e}"))

    def _parse_price(self, price_str: str) -> float:
        """価格文字列を数値にパースする。失敗した場合は 0.0 を返す。"""
        if not price_str:
            return 0.0
        
        try:
            cleaned_str = re.sub(r'[^\d.]', '', price_str)
            return float(cleaned_str) if cleaned_str else 0.0
        except ValueError:
            return 0.0

    def _parse_original_price(self, price_str: str) -> Optional[float]:
        """セール価格文字列を数値にパースする。失敗した場合は None を返す。"""
        if not price_str:
            return None
            
        try:
            cleaned_str = re.sub(r'[^\d.]', '', price_str)
            return float(cleaned_str) if cleaned_str else None
        except ValueError:
            return None

    def _process_file_data(self, file_path: str, mid: str, file_type: str, initial_merchant_name: str):
        """解凍されたCSVファイルを読み込み、バルクインサート/アップデートを実行します。"""
        self.stdout.write(f"▶ ファイル {file_path} の処理を開始 (MID: {mid}, タイプ: {file_type})")
        
        self.total_products_count = 0
        self.total_processed_upserted = 0 
        self.total_inserted = 0
        self.product_data_cache.clear() 
        skipped_rows = 0 
        
        products_to_create: List[Product] = []
        products_to_update: List[Product] = []
        
        file_merchant_name = initial_merchant_name 

        # ORMのフィルターを明確に修正
        existing_products_map: Dict[str, Product] = {
            p.product_id: p for p in Product.objects.filter(manufacturer_id=mid)
        }
        self.stdout.write(f"-> 既存製品 {len(existing_products_map):,} 件をロードしました。")

        try:
            
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f, delimiter='|')
                try:
                    header = next(reader) # ヘッダー行を読み飛ばす
                except StopIteration:
                    self.stdout.write(self.style.WARNING(f"⚠️ ファイル {file_path} は空です。"))
                    return

                for row in reader:
                    self.total_products_count += 1
                    
                    if len(row) < MIN_COLUMNS: 
                        skipped_rows += 1
                        continue
                    
                    # ----------------------------------------------------
                    # 1. CSVカラムからのデータ取得
                    # ----------------------------------------------------
                    product_id = row[CSV_IDX_PRODUCT_ID].strip()
                    name = row[CSV_IDX_PRODUCT_NAME].strip()
                    sku = row[CSV_IDX_SKU].strip() if len(row) > CSV_IDX_SKU else ""
                    
                    primary_cat_field = row[CSV_IDX_PRIMARY_CATEGORY_TEXT].strip() if len(row) > CSV_IDX_PRIMARY_CATEGORY_TEXT else ""
                    secondary_cat_field = row[CSV_IDX_SECONDARY_CATEGORY_TEXT].strip() if len(row) > CSV_IDX_SECONDARY_CATEGORY_TEXT else ""
                    
                    product_url = row[CSV_IDX_PRODUCT_URL].strip() if len(row) > CSV_IDX_PRODUCT_URL else ""
                    image_url = row[CSV_IDX_IMAGE_URL].strip() if len(row) > CSV_IDX_IMAGE_URL else ""
                    short_description = row[CSV_IDX_SHORT_DESCRIPTION].strip() if len(row) > CSV_IDX_SHORT_DESCRIPTION else "" 
                    description = row[CSV_IDX_DESCRIPTION].strip() if len(row) > CSV_IDX_DESCRIPTION else ""
                    price_str = row[CSV_IDX_PRICE].strip() 
                    sale_price_str = row[CSV_IDX_SALE_PRICE].strip() if len(row) > CSV_IDX_SALE_PRICE else ""
                    manufacturer_name = row[CSV_IDX_MANUFACTURER_NAME].strip() if len(row) > CSV_IDX_MANUFACTURER_NAME else "" 
                    
                    if manufacturer_name:
                        file_merchant_name = manufacturer_name
                        
                    if not product_id or not name:
                        continue

                    # ----------------------------------------------------
                    # 2. データ正規化
                    # ----------------------------------------------------
                    db_price = self._parse_price(price_str)
                    db_original_price = self._parse_original_price(sale_price_str)
                    
                    new_primary_cat_raw = self._sanitize_category_text(primary_cat_field)
                    new_sub_cat_raw = self._sanitize_category_text(secondary_cat_field)
                    
                    # Linkshareの主カテゴリは単一ワードとして扱う（既存ロジックを維持）
                    top_level_cat_name = new_primary_cat_raw 
                    product_category_name_for_cache = new_primary_cat_raw 
                    parent_category_name_for_cache = new_primary_cat_raw # 副カテゴリの親は主カテゴリ
                    
                    price = db_price
                    sale_price = db_original_price
                    
                    # ----------------------------------------------------
                    # 3. PrimaryCategoryのキャッシュ構築
                    # ----------------------------------------------------
                    if product_category_name_for_cache:
                        self.primary_category_cache[product_category_name_for_cache] = "" # 主カテゴリは最上位としてキャッシュ
                        
                    if new_sub_cat_raw and parent_category_name_for_cache:
                        # 副カテゴリは～～で区切られている想定
                        sub_category_parts = new_sub_cat_raw.split("～～")
                        for sub_cat in sub_category_parts:
                            sanitized_sub_cat = self._sanitize_category_text(sub_cat)
                            if sanitized_sub_cat:
                                # 既に他のファイルで登録されていたとしても、ここでは上書きしない（同じ親が設定されるはず）
                                if sanitized_sub_cat not in self.primary_category_cache or not self.primary_category_cache[sanitized_sub_cat]:
                                    self.primary_category_cache[sanitized_sub_cat] = parent_category_name_for_cache
                                
                    # ----------------------------------------------------
                    # 4. Productの作成または更新
                    # ----------------------------------------------------
                    existing_product = existing_products_map.get(product_id)

                    product: Product
                    if existing_product:
                        # 既存製品の更新
                        product = existing_product
                        is_modified = False
    
                        # 価格関連
                        if product.price != db_price:
                            product.price = db_price
                            is_modified = True
                        if product.original_price != db_original_price:
                            product.original_price = db_original_price
                            is_modified = True
    
                        # カテゴリテキストの更新
                        if product.primary_category_text != new_primary_cat_raw:
                            product.primary_category_text = new_primary_cat_raw
                            is_modified = True
                        
                        if product.main_category_name != top_level_cat_name:
                            product.main_category_name = top_level_cat_name
                            is_modified = True
                            
                        if product.sub_category_text != new_sub_cat_raw:
                            product.sub_category_text = new_sub_cat_raw
                            is_modified = True
                                
                        # その他フィールド
                        if product.product_name != name:
                            product.product_name = name
                            is_modified = True
                        if product.sku != sku:
                            product.sku = sku
                            is_modified = True
                        if product.manufacturer_id != mid:
                            product.manufacturer_id = mid 
                            is_modified = True
                        if product.manufacturer_name != file_merchant_name:
                            product.manufacturer_name = file_merchant_name
                            is_modified = True
                                
                        if product.description != description:
                            product.description = description
                            is_modified = True
                        if product.product_url != product_url:
                            product.product_url = product_url
                            is_modified = True
                        if product.image_url != image_url:
                            product.image_url = image_url
                            is_modified = True
                                
                        if is_modified:
                            # updated_at を明示的に更新
                            product.updated_at = datetime.now(timezone.utc)
                            products_to_update.append(product)
                            existing_products_map.pop(product_id, None) # 更新対象から削除
                        # else:
                        #     変更がない場合は何もしない (updated_atも更新しない)
                    else:
                        # 新規作成
                        product = Product(
                            product_id=product_id,
                            product_name=name,
                            price=db_price,
                            manufacturer_id=mid, 
                            sku=sku,
                            manufacturer_name=file_merchant_name, 
                            original_price=db_original_price,
                            description=description,
                            product_url=product_url,
                            image_url=image_url,
                            primary_category_text=new_primary_cat_raw,
                            main_category_name=top_level_cat_name,
                            sub_category_text=new_sub_cat_raw,
                        )
                        products_to_create.append(product)

                    # 5. ProductData キャッシュに情報を追加
                    # 新規・更新に関わらず、マスターコマンドでのリレーション作成用にキャッシュする
                    self.product_data_cache.append(
                        ProductData(
                            product_id=product_id, name=name, sku=sku, 
                            manufacturer_name=file_merchant_name, price=price, 
                            sale_price=sale_price, description=description, 
                            short_description=short_description,
                            product_url=product_url, 
                            image_url=image_url, 
                            primary_category_text=product_category_name_for_cache,
                            secondary_category_text=parent_category_name_for_cache,
                            mid=mid, product_instance=product
                        )
                    )
                        
                    if len(products_to_create) >= CHUNK_SIZE or len(products_to_update) >= CHUNK_SIZE:
                        self._perform_bulk_upsert(products_to_create, products_to_update, mid)
                        products_to_create.clear()
                        products_to_update.clear()
                        # 進捗をロギング
                        self.stdout.write(f"-> MID {mid}: {self.total_products_count:,} 行を処理 ({self.total_processed_upserted:,} 件投入/更新)")

            # CSV処理の終了
            self._perform_bulk_upsert(products_to_create, products_to_update, mid)

            self._update_merchant_source(mid, file_merchant_name) 

            # 最終報告メッセージにスキップ件数を表示
            final_message = f"🎉 DB投入完了: 全 {self.total_products_count:,} 行の処理が完了。"
            final_message += f"データベースに合計 {self.total_processed_upserted:,} 件のレコードを投入/更新しました (新規作成: {self.total_inserted:,} 件)。"
            
            if skipped_rows > 0:
                final_message += f" ({skipped_rows:,} 件はデータ不備により処理対象外としました)"
                
            self.stdout.write(self.style.SUCCESS(final_message))
            
            self.report_results.append({
                'id': mid,
                'type': file_type,
                'status': '✅ 成功',
                'name': file_merchant_name,
                'count': self.total_processed_upserted
            })
                
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ ファイル {file_path} 処理中に致命的なエラー: {type(e).__name__} - {e}"))
            self.report_results.append({
                'id': mid,
                'type': file_type,
                'status': f'❌ 失敗: {type(e).__name__}',
                'name': initial_merchant_name,
                'count': 0
            })
    
    def _perform_bulk_upsert(self, create_list: List[Product], update_list: List[Product], mid: str):
        """バルクインサートとバルクアップデートをトランザクション内で実行する"""
        with transaction.atomic():
            if create_list:
                created_objs = Product.objects.bulk_create(create_list)
                self.total_inserted += len(created_objs)
                self.total_processed_upserted += len(created_objs)
            
            if update_list:
                update_fields = [
                    'product_name', 'price', 'sku', 'manufacturer_id', 'manufacturer_name', 'original_price', 
                    'description', 'product_url', 
                    'image_url', 'primary_category_text', 
                    'main_category_name', 'sub_category_text', 
                    'updated_at' # updated_atを明示的に更新することで、タイムスタンプを最新にする
                ]
                Product.objects.bulk_update(update_list, update_fields)
                self.total_processed_upserted += len(update_list)


# ----------------------------------------------------------------------
    # メイン処理（handle）
    # ----------------------------------------------------------------------

    # 🚨 修正: available_mids を引数で受け取るようにする
    def handle(self, *args, available_mids: Set[str] = None, **options):
        # 💡 修正: メソッド全体の処理を try で囲む
        try:
            self.stdout.write(self.style.NOTICE('--- [Linkshare FTP 同期] 処理を開始 ---'))

            # CSVフィールドサイズの制限を最初に設定
            try:
                csv.field_size_limit(sys.maxsize)
            except OverflowError:
                csv.field_size_limit(131072) 
            except Exception as e:
                self.stderr.write(self.style.ERROR(f"❌ CSVフィールドサイズ設定中にエラー: {e}"))
                return

            # 1. 処理対象ファイルリストの決定
            # マスターコマンドから available_mids が渡され、かつキャッシュが存在する場合、それを使用
            if available_mids is not None and available_mids and self.target_files_cache:
                # target_files_cache は (mid, filename, file_type) のリスト
                target_files = [
                    (mid, filename, file_type) 
                    for mid, filename, file_type in self.target_files_cache 
                    if mid in available_mids
                ]
                self.stdout.write(self.style.NOTICE(f"-> マスターコマンドから受け取ったMID ({len(available_mids)}件) でキャッシュされたファイルリストをフィルタリングします。"))
            
            else:
                # 単体実行時またはマスターコマンドが引数を渡さなかった場合
                self.stdout.write(self.style.NOTICE("-> 単体実行または引数/キャッシュがないため、内部でファイルリストを取得します。"))
                ftp_for_list = self._get_ftp_connection() 
                if not ftp_for_list:
                    self.stdout.write(self.style.NOTICE("FTP接続に失敗しました。終了します。"))
                    return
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
                
            # 2. 個別ファイルの処理ループ
            HUGE_MERCHANT_MIDS = ["46164"] 

            for mid, filename, file_type in target_files:
                
                if mid in HUGE_MERCHANT_MIDS:
                    self.stdout.write(self.style.WARNING(
                        f"\n[スキップ] MID: {mid} は巨大ファイルIDのため、FTP/CSV処理をスキップしました。"
                    ))
                    self.report_results.append({
                        'id': mid,
                        'type': file_type,
                        'status': '⚠️ スキップ',
                        'name': f"MID: {mid}",
                        'count': 0
                    })
                    continue
                
                # ⚠️ 修正: ftp変数を None で初期化し、finallyブロックでのチェックを安全にする
                ftp: Optional[ftplib.FTP] = None
                
                # 3. 個別ファイルダウンロード用の接続を確立
                ftp = self._get_ftp_connection() 
                if not ftp:
                    self.stderr.write(self.style.ERROR(f"❌ MID {mid} の処理のためのFTP接続に失敗しました。スキップします。"))
                    self.report_results.append({
                        'id': mid,
                        'type': file_type,
                        'status': '❌ 接続失敗',
                        'name': f"MID: {mid}",
                        'count': 0
                    })
                    continue 

                self.stdout.write(self.style.NOTICE(f"\n[処理開始] MID: {mid}, ファイル: {filename}, タイプ: {file_type}"))
                
                local_file_path_gz = f"/tmp/{filename}"
                local_file_path_txt = local_file_path_gz.replace(".gz", "")
                merchant_name_placeholder = f"MID: {mid}"
                
                try:
                    # 4. ファイルのダウンロードと解凍
                    self.stdout.write("-> ファイルのダウンロードを開始...")
                    with open(local_file_path_gz, 'wb') as local_file:
                        ftp.retrbinary(f'RETR {filename}', local_file.write) 
                    self.stdout.write("-> ファイルの解凍を開始...")
                
                    with gzip.open(local_file_path_gz, 'rb') as f_in:
                        with open(local_file_path_txt, 'wb') as f_out:
                            shutil.copyfileobj(f_in, f_out)
                
                    # 5. CSV処理とDBへのバルクインサート/アップデート
                    self._process_file_data(local_file_path_txt, mid, file_type, merchant_name_placeholder)
                    
                except Exception as e:
                    # ダウンロード/解凍または処理中にエラーが発生した場合
                    self.stderr.write(self.style.ERROR(f"❌ MID {mid} の処理中に予期せぬエラーが発生しました: {type(e).__name__} - {e}"))
                    if not any(r['id'] == mid and '失敗' in r['status'] for r in self.report_results):
                        self.report_results.append({
                            'id': mid,
                            'type': file_type,
                            'status': f'❌ 強制終了: {type(e).__name__}',
                            'name': merchant_name_placeholder,
                            'count': 0
                        })
                finally:
                    # 6. クリーンアップ
                    if os.path.exists(local_file_path_gz):
                        os.remove(local_file_path_gz)
                    if os.path.exists(local_file_path_txt):
                        os.remove(local_file_path_txt)
                    self.stdout.write("-> 一時ファイルのクリーンアップ完了。")
                    
                    try:
                        # ⚠️ 修正: ftp is not None で安全にクローズ
                        if ftp is not None: 
                            ftp.quit()
                            self.stdout.write(f"🌐 MID {mid} のFTP接続をクローズしました。")
                    except Exception as e:
                        self.stderr.write(self.style.WARNING(f"⚠️ MID {mid} のFTP接続クローズ中にエラー: {e}"))
                            
        # 💡 修正: handle メソッド全体のエラーをここでキャッチする
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ 処理全体の実行中に予期せぬエラーが発生しました: {type(e).__name__} - {e}"))
        finally:
            self.stdout.write(self.style.NOTICE("--- FTP処理を終了します ---"))