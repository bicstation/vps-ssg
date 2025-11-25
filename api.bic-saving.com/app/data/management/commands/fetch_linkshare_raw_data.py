"""
==============================================================================
APIサブコマンド: Linkshare API 生データ取得 (fetch_linkshare_raw_data)
==============================================================================
責務:
    1. Linkshareの広告主一覧APIを呼び出し、最新の全広告主MIDリストと**マーチャント名**を取得し、MerchantSourceに登録/更新する。
    2. 取得したMIDリストを基に、ユーザー指定のロジックでAPI処理対象MIDリストを決定する。
       - source='FTP' かつ product_count > 0 のMID (FTPで正常取得済み) を除外
       - source='API' かつ product_count = 0 のMID (APIで0件確定済み) を除外
       - 強制排除MIDリストは常に含める
    3. ApiRawDataに未処理データが残っているMIDは、API呼び出しをスキップする。
    4. 各MIDに対し、Linkshare製品データ取得API (Product API) を呼び出す。
    5. ApiRawDataへの投入が完了した後、MerchantSourceの最終同期日時と製品件数を更新する。
    6. 最終的に、処理された各MIDの結果を整形された表として出力する。
==============================================================================
"""

import os
import requests
import base64
import time
import xmltodict
import json 
import math
import sys
import textwrap 
from datetime import datetime, timezone
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db import connection
from django.db.models import Q 
from typing import List, Dict, Any, Optional, Set, Tuple, Callable

# 💡 データベースモデルのインポート（環境に合わせて利用してください）
try:
    from data.models import (
        Product,
        PrimaryCategory,
        ProductCategory,
        ApiRawData,      
        MerchantSource,   
    )
except ImportError:
    # 開発環境やテスト用にモッククラスを定義
    class MockModel:
        _meta = type('_meta', (object,), {'db_table': 'mock_table'})
        objects = type('MockManager', (object,), {'update_or_create': lambda *a, **kw: (None, False)})
    class MockMerchantSource: 
        _meta = type('_meta', (object,), {'db_table': 'mock_merchant_source'})
        objects = type('MockManager', (object,), {
            'update_or_create': lambda *a, **kw: (None, False),
            'filter': lambda *a, **kw: type('MockQuerySet', (object,), {
                'count': lambda: 76, 
                'update': lambda *a, **kw: 1,
                'values_list': lambda *a, **kw: [2880, 53442] 
            })() 
        })
    Product = PrimaryCategory = ProductCategory = MockModel
    ApiRawData = MockModel
    MerchantSource = MockMerchantSource 

# ==============================================================================
# 接続・設定情報 
# ==============================================================================
LS_API_CLIENT_ID = os.getenv("LS_API_CLIENT_ID")
LS_API_CLIENT_SECRET = os.getenv("LS_API_CLIENT_SECRET")
LS_API_TOKEN_URL = os.getenv("LS_API_TOKEN_URL", "https://api.linksynergy.com/token")
LS_API_ADVERTISER_URL = os.getenv(
    "LS_API_ADVERTISER_URL", "https://api.linksynergy.com/advertisersearch/1.0"
)
LS_API_PRODUCT_SEARCH_URL = os.getenv(
    "LS_API_PRODUCT_SEARCH_URL", "https://api.linksynergy.com/productsearch/1.0"
)
LS_ACCOUNT_ID = os.getenv("LS_ACCOUNT_ID", "3750988") 

MAX_RESULTS_PER_PAGE = 100
MAX_API_PRODUCTS_LIMIT = 5000 

# 💡 FTPによる処理をスキップしAPIに回す特定のMIDを定義（ユーザー指定のリスト）
EXCLUDED_FTP_MIDS: Set[str] = {"46164", "2880", "53442"} 

# ==============================================================================
# API通信クラス (LinkshareApiFetcher)
# ==============================================================================
class LinkshareApiFetcher:
    
    def __init__(self):
        self.client_id = LS_API_CLIENT_ID
        self.client_secret = LS_API_CLIENT_SECRET
        self.token_url = LS_API_TOKEN_URL
        self.advertiser_url = LS_API_ADVERTISER_URL
        self.product_search_url = LS_API_PRODUCT_SEARCH_URL
        self.account_id = LS_ACCOUNT_ID
        self.access_token: Optional[str] = None
        self.token_expiry: float = 0

    def _generate_token_key(self) -> str:
        client_credentials = f"{self.client_id}:{self.client_secret}"
        token_key_bytes = base64.b64encode(client_credentials.encode("utf-8"))
        return token_key_bytes.decode("utf-8")
    
    def _get_access_token(self, stdout: Callable[[str], None] = sys.stdout.write) -> Optional[str]:
        if self.access_token and self.token_expiry > time.time(): return self.access_token
        if not all([self.client_id, self.client_secret]):
            stdout("-> ❌ API認証情報が不足しています。（環境変数: LS_API_CLIENT_ID/SECRET）\n"); return None
        token_key = self._generate_token_key()
        headers = {"Authorization": f"Basic {token_key}", "Content-Type": "application/x-www-form-urlencoded"}
        post_data = {"grant_type": "client_credentials", "scope": self.account_id}
        try:
            response = requests.post(self.token_url, headers=headers, data=post_data, timeout=10)
            if response.status_code != 200:
                stdout(f"-> ❌ トークン取得HTTPエラー ({response.status_code}): {response.text}\n"); return None
            response.raise_for_status()
            token_info = response.json()
            self.access_token = token_info.get("access_token")
            self.token_expiry = time.time() + token_info.get("expires_in", 3600) - 60
            return self.access_token
        except requests.exceptions.RequestException as e:
            stdout(f"-> ❌ トークン取得エラー: {e}\n"); return None

    
    def fetch_advertisers(self, stdout: Callable[[str], None] = sys.stdout.write) -> Optional[Dict[str, str]]:
        """
        Linkshare Advertiser Search APIから全広告主のMIDとNameの辞書を取得する。
        🌟 修正点: 戻り値を Set[str] から Dict[str, str] に変更
        """
        stdout("-> 広告主一覧API (/advertisersearch/1.0) を呼び出し中...\n")
        token = self._get_access_token(stdout=stdout)
        if not token:
            stdout("❌ トークン取得失敗。広告主一覧の取得を中止します。\n")
            return None

        headers = {"Authorization": f"Bearer {token}", "Accept": "application/xml"}
        
        try:
            response = requests.get(self.advertiser_url, headers=headers, timeout=30)
            response.raise_for_status()

            if "error" in response.text.lower() or "<ErrorID>" in response.text:
                stdout(f"❌ 広告主一覧APIエラーレスポンス: {response.text}\n")
                return None
                
            parsed_dict = xmltodict.parse(response.content)
            midlist = parsed_dict.get("result", {}).get("midlist", {})

            merchants_raw = midlist.get("merchant")
            if merchants_raw is None:
                return {}
            
            merchants = [merchants_raw] if isinstance(merchants_raw, dict) else merchants_raw
            
            # 🌟 修正点: MIDをキー、Nameを値とする辞書を作成
            advertiser_merchants = {}
            for m in merchants:
                mid = str(m.get("mid"))
                name = m.get("merchantname")
                if mid and name:
                    advertiser_merchants[mid] = name
            
            stdout(f"-> 広告主一覧APIから {len(advertiser_merchants):,} 件のMIDと名称を取得しました。\n")
            return advertiser_merchants

        except requests.exceptions.RequestException as e:
            stdout(f"❌ 広告主一覧API通信エラー: {e}\n")
            return None
        except Exception as e:
            stdout(f"❌ 広告主一覧APIデータ処理エラー: {e}\n")
            return None

    def fetch_products_by_mid(
        self, mid: str, keyword: Optional[str] = None, stdout: Callable[[str], None] = sys.stdout.write, debug_xml_limit: int = 0
    ) -> Optional[List[Dict[str, Any]]]:
        token = self._get_access_token(stdout=stdout);
        if not token: return None
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/xml"}
        all_products_processed = []; total_matches = -1; current_page = 1; total_pages = 1
        max_limit_pages = math.ceil(MAX_API_PRODUCTS_LIMIT / MAX_RESULTS_PER_PAGE) 
        while total_matches == -1 or current_page <= total_pages:
            try:
                params = {"mid": mid, "max": MAX_RESULTS_PER_PAGE, "page": current_page}
                if keyword: params["keyword"] = keyword
                response = requests.get(
                    self.product_search_url, headers=headers, params=params, timeout=30
                )
                response.raise_for_status()
                if "error" in response.text.lower() or "<ErrorID>" in response.text:
                    stdout(f"-> ❌ APIエラーレスポンス (MID: {mid}, Page: {current_page}): {response.text}\n"); return None
                parsed_dict = xmltodict.parse(response.content); result = parsed_dict.get("result", {})
                if total_matches == -1:
                    total_matches_str = result.get("TotalMatches", "0"); total_matches = int(total_matches_str)
                    calculated_total_pages = math.ceil(total_matches / MAX_RESULTS_PER_PAGE)
                    total_pages = min(max(1, calculated_total_pages), max_limit_pages)
                    stdout(f"  -> 総マッチ数 (API報告): {total_matches:,} 件."
                        f" 取得上限: {MAX_API_PRODUCTS_LIMIT:,} 件. 最終取得ページ数: {total_pages} ページ.\n"
                    );
                    if total_matches == 0: return []
                items_raw = result.get("item");
                if items_raw is None: break 
                items = [items_raw] if isinstance(items_raw, dict) else items_raw
                for item in items:
                    product_id = item.get("productid", item.get("sku", "N/A"))
                    all_products_processed.append(
                        {"product_id": product_id, "manufacturer_id": str(item.get("mid", mid)), "__raw_item_data": item,}
                    )
                stdout(f"  -> ページ {current_page}/{total_pages} 処理完了. (現時点合計: {len(all_products_processed):,} 件)\n")
                if current_page >= total_pages: break
                current_page += 1; time.sleep(0.5)
            except requests.exceptions.RequestException as e:
                stdout(f"-> ❌ API通信エラー (MID: {mid}, Page: {current_page}): {e}\n"); return None
            except Exception as e:
                stdout(f"-> ❌ データ処理エラー (MID: {mid}, Page: {current_page}): {e}\n"); return None
        return all_products_processed


# ==============================================================================
# Django 管理コマンドクラス
# ==============================================================================

class Command(BaseCommand):
    help = "LinkShare APIから全マーチャント、または指定マーチャントのデータを取得し、apirawdataテーブルに生のXML解析結果（ネスト構造）を投入します。"

    def add_arguments(self, parser):
        parser.add_argument(
            "--mid", type=str, default=None, required=False, help="商品を取得する単一のマーチャントIDを指定します。"
        )
        parser.add_argument(
            "--keyword", type=str, default=None, help="商品検索APIで使用するキーワードを指定します。"
        )
        parser.add_argument(
            "--truncate", action="store_true", help="ApiRawData の全データを削除してから処理を開始します。"
        )
        parser.add_argument(
            "--debug-xml-limit", type=int, default=0, help="Raw XML出力を制限するページ数を指定します。"
        )
        
    def _truncate_tables(self):
        self.stdout.write(self.style.WARNING("⚠️ データベースの TRUNCATE 処理を開始します..."))
        ar_table = ApiRawData._meta.db_table 
        tables_to_truncate = [ar_table]
        table_list = ", ".join(tables_to_truncate)
        self.stdout.write(f"-> 削除対象テーブル: {table_list}")
        try:
            with connection.cursor() as cursor:
                sql = f"TRUNCATE TABLE {table_list} RESTART IDENTITY CASCADE;"
                cursor.execute(sql)
                self.stdout.write(self.style.NOTICE(f"  -> {table_list} をTRUNCATEしました。"))
            self.stdout.write(self.style.SUCCESS("✅ TRUNCATE 完了: ApiRawData テーブルのデータが削除されました。"))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f'❌ TRUNCATE処理中にデータベースエラーが発生しました: {e}'))
            raise e
            
    @transaction.atomic
    def _update_merchant_source_success(self, mid: str, record_count: int):
        """
        APIでの商品取得成功または0件確定時にMerchantSourceを更新する
        """
        try:
            # 🌟 修正済み: source='API' を明示的に追加 (0件スキップロジックの起動のため)
            MerchantSource.objects.filter(merchant_id=mid).update(
                source='API',
                last_synced_at=datetime.now(timezone.utc),
                product_count=record_count, 
            )
            self.stdout.write(
                self.style.NOTICE(f"  -> MerchantSourceを更新しました。件数: {record_count:,}件 (Source: API)")
            )
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ MerchantSource (MID: {mid}) の更新に失敗しました: {e}"))
            
    def _display_final_report(self, report_results: List[Dict[str, Any]], total_inserted: int, total_updated: int):
        """処理されたMIDごとの結果を整形された表として出力する。"""
        self.stdout.write(self.style.NOTICE("\n" + "="*80))
        self.stdout.write(self.style.NOTICE("         ✨ API データ取得・投入 結果レポート (MID 別) ✨"))
        self.stdout.write(self.style.NOTICE("="*80 + "\n"))

        # テーブルヘッダーと幅設定
        headers = ["MID", "ステータス", "新規作成", "更新件数", "合計投入件数"]
        col_widths = [10, 20, 15, 15, 18]
        
        header_line = f"{headers[0]:<{col_widths[0]}}{headers[1]:<{col_widths[1]}}{headers[2]:>{col_widths[2]}}{headers[3]:>{col_widths[3]}}{headers[4]:>{col_widths[4]}}"
        self.stdout.write(header_line)
        self.stdout.write("-" * 80)

        for result in report_results:
            mid = result['mid']
            status = result['status']
            inserted = f"{result['inserted']:,}" if result.get('inserted') is not None else 'N/A'
            updated = f"{result['updated']:,}" if result.get('updated') is not None else 'N/A'
            total = f"{result['total']:,}" if result.get('total') is not None else 'N/A'
            
            # ⚠️ レポートの「⚠️...」問題を修正: 文字列切り詰めを調整
            if "ApiRawData未処理のためスキップ" in status:
                display_status = "⚠️ ApiRawData未処理"
            else:
                display_status = status
            
            # ステータスに応じて色付け
            status_style = lambda x: x
            if "成功 (データ投入)" in display_status:
                status_style = self.style.SUCCESS
            elif "0件" in display_status or "ApiRawData未処理" in display_status:
                status_style = self.style.WARNING
            elif "エラー" in display_status:
                status_style = self.style.ERROR
            
            # 切り詰めを避け、幅に合わせて整形
            status_styled = status_style(display_status).ljust(col_widths[1] + (len(display_status) - len(display_status.encode('utf-8')) + 10))

            # データを整形して出力
            row = (
                f"{mid:<{col_widths[0]}}"
                f"{status_styled}"  
                f"{inserted:>{col_widths[2]}}"
                f"{updated:>{col_widths[3]}}"
                f"{total:>{col_widths[4]}}"
            )
            self.stdout.write(row.strip())

        self.stdout.write("-" * 80)
        self.stdout.write(self.style.NOTICE(f"総計: 新規作成 {total_inserted:,} 件, 更新 {total_updated:,} 件"))
        self.stdout.write(self.style.NOTICE("="*80))

    def handle(self, *args, **options):
        single_mid = options["mid"]
        keyword = options["keyword"]
        should_truncate = options["truncate"]
        debug_xml_limit = options["debug_xml_limit"] 

        fetcher = LinkshareApiFetcher()
        
        mids_to_process: Set[str] = set()
        
        # 💡 レポート結果を格納するリストを初期化
        self.report_results: List[Dict[str, Any]] = []
        
        if single_mid:
            mids_to_process = {single_mid}
            self.stdout.write(self.style.NOTICE(f"--- 単一MID ({single_mid}) のデータ取得を開始 ---"))
        else:
            self.stdout.write(self.style.NOTICE("--- MerchantSourceからAPI対象MIDのリストを取得 ---"))
            
            try:
                # 1. 広告主一覧 API の呼び出し
                # 🌟 修正1: 戻り値がMID:Nameの辞書になりました
                live_api_merchants: Optional[Dict[str, str]] = fetcher.fetch_advertisers(stdout=self.stdout.write)
                if live_api_merchants is None:
                    self.stderr.write(self.style.ERROR("❌ 広告主一覧APIからのMID取得に失敗したため、処理を中断します。"))
                    return

                # 🌟 修正2: 広告主一覧から取得した全MIDのリスト
                live_api_mids = set(live_api_merchants.keys())
                
                # 2. MerchantSource に全広告主を登録/更新 (マーチャント名をマッピング)
                self.stdout.write("-> MerchantSource に全広告主を登録・更新（名称マッピング）中...")
                with transaction.atomic():
                    for mid, name in live_api_merchants.items():
                        MerchantSource.objects.update_or_create(
                            merchant_id=mid,
                            defaults={'merchant_name': name} # 👈 マーチャント名マッピング
                        )
                self.stdout.write(self.style.SUCCESS(f"-> {len(live_api_merchants):,} 件の MerchantSource が登録/更新されました。"))
                
                
                # 3. DBからFTP成功MIDのリストを取得
                ftp_success_mids_db_qs = MerchantSource.objects.filter(
                    source='FTP', 
                    product_count__gt=0
                )
                ftp_success_mids_db = set(str(mid) for mid in ftp_success_mids_db_qs.values_list('merchant_id', flat=True))

                # 4. DBからAPIで0件だったMIDのリストを取得 (次回処理から除外)
                api_zero_mids_db_qs = MerchantSource.objects.filter(
                    source='API', 
                    product_count=0
                )
                api_zero_mids_db = set(str(mid) for mid in api_zero_mids_db_qs.values_list('merchant_id', flat=True))
                
                # 5. FTP強制排除MIDリスト
                ftp_excluded_mids_set = EXCLUDED_FTP_MIDS
                
                
                # 6. デバッグ出力と計算
                total_mids = len(live_api_mids)
                ftp_success_mids_count = len(ftp_success_mids_db)
                api_zero_mids_count = len(api_zero_mids_db) 
                
                # データベース上のFTP強制排除MID件数（デバッグ用）
                ftp_excluded_mids_count = MerchantSource.objects.filter(
                    merchant_id__in=[str(mid) for mid in ftp_excluded_mids_set],
                    source='FTP' 
                ).count()
                
                
                self.stdout.write(self.style.NOTICE("\n--- 処理対象MID決定ロジック (デバッグ情報) ---"))
                self.stdout.write(f"  - **APIから取得した全広告主数 (ASP広告主一覧):** {total_mids:,} 件")
                self.stdout.write(f"  - DB上のFTPでデータ投入成功した広告主 (product_count > 0): {ftp_success_mids_count:,} 件")
                self.stdout.write(self.style.WARNING(f"  - **DB上のAPIで0件だった広告主 (次回処理から除外):** {api_zero_mids_count:,} 件"))
                self.stdout.write(f"  - FTP強制排除リストに含まれる広告主 (APIへ): {ftp_excluded_mids_count:,} 件 ({', '.join(EXCLUDED_FTP_MIDS)})")
                
                # 7. 最終的なMIDセットの計算（セット演算）
                # 除外対象: FTP成功MID または APIで0件だったMID
                excluded_from_api = ftp_success_mids_db | api_zero_mids_db

                # (1) 全MIDから除外対象を引く (FTP成功 + APIゼロ)
                base_api_targets = live_api_mids - excluded_from_api
                
                # (2) 強制排除MID（全て）を加える
                mids_to_process = base_api_targets | ftp_excluded_mids_set

                # 8. 計算ロジック表示 (ユーザーの計算式にAPIゼロ件の要素を追加)
                self.stdout.write(self.style.NOTICE("\n--- 最終的な API 取得対象 MID の計算ロジック ---"))
                self.stdout.write(
                    f"  [API対象MID] = ([ASP広告主一覧]: {total_mids:,}) - ([FTP成功広告主]: {ftp_success_mids_count:,})"
                    f" - ([APIで0件だった広告主]: {api_zero_mids_count:,}) + ([FTP強制排除MID]: {len(ftp_excluded_mids_set):,})"
                )
                
                # 理論上の算術計算（重複を考慮しない単純計算）
                calculated_api_mids_count_arithmetic = total_mids - ftp_success_mids_count - api_zero_mids_count + len(ftp_excluded_mids_set)
                
                self.stdout.write(f"  理論上のAPI対象MID件数 (算術): {calculated_api_mids_count_arithmetic:,} 件")
                self.stdout.write(f"  実際にセット演算で抽出されたAPI対象MID件数: {len(mids_to_process):,} 件")

            except Exception as e:
                self.stderr.write(self.style.ERROR(f"❌ MID抽出中にエラーが発生しました: {e}"))
                return
            
            if not mids_to_process:
                self.stdout.write(self.style.WARNING("⚠️ 処理対象となるMIDが見つかりませんでした。処理を終了します。"))
                return
            
            self.stdout.write(self.style.NOTICE(f"-> 処理対象MID数 (新ロジック): {len(mids_to_process)} 件"))
        
        # TRUNCATE処理 
        if should_truncate:
            self._truncate_tables()
        
        total_inserted = 0
        total_updated = 0
        
        # -------------------------------------------------------------
        # 2. メインループ処理
        # -------------------------------------------------------------
        
        for mid in sorted(list(mids_to_process)):
            self.stdout.write(self.style.NOTICE(f"\n--- 処理開始: MID {mid} ---"))

            if ApiRawData.objects.filter(unique_key__startswith=f'{mid}-', is_processed=False).exists():
                 status = "⚠️ ApiRawData未処理のためスキップ"
                 self.stdout.write(self.style.WARNING(f"⚠️ MID {mid} の未処理 ApiRawData が残っています (is_processed=False)。 API呼び出しをスキップし、既存データを利用します。"))
                 
                 # レポートに追加 (スキップ)
                 self.report_results.append({
                     'mid': mid, 'status': status, 'inserted': 0, 'updated': 0, 'total': 0
                 })
                 continue 
            
            products_data = fetcher.fetch_products_by_mid(
                mid=mid, keyword=keyword, stdout=self.stdout.write, debug_xml_limit=debug_xml_limit
            )

            if products_data is None:
                status = "❌ API呼び出しエラー"
                self.stdout.write(self.style.ERROR(f"❌ MID {mid} の商品データの取得に失敗しました。スキップします。"))
                
                # レポートに追加 (エラー)
                self.report_results.append({
                    'mid': mid, 'status': status, 'inserted': 0, 'updated': 0, 'total': 0
                })
                continue
            
            
            if not products_data:
                status = "✅ 成功 (0件)"
                # 0件だった場合、MerchantSourceを更新し、次回処理から除外するフラグを立てる
                self._update_merchant_source_success(mid, 0)
                self.stdout.write(self.style.WARNING(f"⚠️ MID {mid} は商品数が0件です。ApiRawDataへの投入はスキップします。"))
                
                # レポートに追加 (0件)
                self.report_results.append({
                    'mid': mid, 'status': status, 'inserted': 0, 'updated': 0, 'total': 0
                })
                continue
            
            
            self.stdout.write(
                self.style.SUCCESS(
                    f"✅ MID {mid}: {len(products_data):,} 件の商品データを取得しました。apirawdataへの投入を開始します。"
                )
            )
            
            inserted_count = 0
            updated_count = 0

            try:
                with transaction.atomic():
                    for product_data in products_data:
                        
                        raw_data_json = json.dumps(
                            product_data["__raw_item_data"], 
                            ensure_ascii=False 
                        )
                        
                        manufacturer_id = product_data["manufacturer_id"]
                        product_id = product_data["product_id"]
                        
                        if product_id == "N/A":
                            self.stderr.write(self.style.ERROR(f"⚠️ MID {mid} の商品に一意なIDが見つかりません。スキップ。"))
                            continue

                        unique_key = f"{manufacturer_id}-{product_id}"[:512]
                        
                        defaults = {
                            "raw_json": raw_data_json, 
                            "api_endpoint": LS_API_PRODUCT_SEARCH_URL[:255], 
                            "is_processed": False,
                        }

                        product_obj, created = ApiRawData.objects.update_or_create(
                            unique_key=unique_key, 
                            defaults=defaults,
                        )
                        
                        if created:
                            inserted_count += 1
                        else:
                            updated_count += 1
                            
                    total_inserted += inserted_count
                    total_updated += updated_count

                    status = "✅ 成功 (データ投入)"
                    self.stdout.write(
                        self.style.SUCCESS(
                            f"\n🎉 MID {mid} の投入完了: 新規作成 {inserted_count:,} 件, 更新 {updated_count:,} 件。"
                        )
                    )
                
                total_records = inserted_count + updated_count
                self._update_merchant_source_success(mid, total_records)
                
                # レポートに追加 (成功)
                self.report_results.append({
                    'mid': mid, 'status': status, 'inserted': inserted_count, 'updated': updated_count, 'total': total_records
                })


            except Exception as e:
                status = "❌ DB投入エラー"
                self.stderr.write(
                    self.style.ERROR(f"❌ MID {mid} のDB投入中にエラーが発生しました: {e}")
                )
                # レポートに追加 (DBエラー)
                self.report_results.append({
                    'mid': mid, 'status': status, 'inserted': 0, 'updated': 0, 'total': 0
                })
                continue


        # -------------------------------------------------------------
        # 3. 最終レポートの出力
        # -------------------------------------------------------------
        self._display_final_report(self.report_results, total_inserted, total_updated)
        
        self.stdout.write(self.style.NOTICE("--- 処理を終了します ---"))