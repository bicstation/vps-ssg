import os
import requests
import base64
import time
import xmltodict
import math
import sys
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db import connection
from typing import List, Dict, Any, Optional, Set, Tuple

# モデル名（Product）は環境に合わせてください
from data.models import (
    Product,
    PrimaryCategory,
    ProductCategory,
)

# 共通ユーティリティのインポート (カテゴリ階層をキャッシュに格納する関数)
from data.category_utils import process_categories_for_product

# ==============================================================================
# 接続・設定情報 
# ==============================================================================

# 環境変数からAPI接続情報を取得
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
# 🚨 修正: API仕様の最大5,000件に制限
MAX_API_PRODUCTS_LIMIT = 5000 

# ==============================================================================
# API通信クラス
# ==============================================================================


class LinkshareApiFetcher:
    """LinkShare APIのOAuth認証と通信を担うクラス。"""

    def __init__(self):
        self.client_id = LS_API_CLIENT_ID
        self.client_secret = LS_API_CLIENT_SECRET
        self.token_url = LS_API_TOKEN_URL
        self.advertiser_url = LS_API_ADVERTISER_URL
        self.product_search_url = LS_API_PRODUCT_SEARCH_URL
        self.account_id = LS_ACCOUNT_ID
        self.access_token: Optional[str] = None
        self.token_expiry: float = 0
        # sys.stdout を利用するためにインポート

    def _generate_token_key(self) -> str:
        client_credentials = f"{self.client_id}:{self.client_secret}"
        token_key_bytes = base64.b64encode(client_credentials.encode("utf-8"))
        return token_key_bytes.decode("utf-8")

    def _get_access_token(self) -> Optional[str]:
        """OAuth 2.0フローでアクセストークンを取得または更新する。"""
        if self.access_token and self.token_expiry > time.time():
            return self.access_token

        if not all([self.client_id, self.client_secret]):
            print("-> ❌ API認証情報が不足しています。")
            return None

        token_key = self._generate_token_key()

        # 🚨 修正: 'Basic' から LinkShare仕様の 'Bearer' に変更
        headers = {
            "Authorization": f"Bearer {token_key}",
            "Content-Type": "application/x-www-form-urlencoded",
        }
        # 🚨 修正: grant_type=password と scope={account-id} のみを使用
        post_data = {"grant_type": "password", "scope": self.account_id}

        try:
            response = requests.post(
                self.token_url, headers=headers, data=post_data, timeout=10
            )

            if response.status_code != 200:
                print(
                    f"-> ❌ トークン取得HTTPエラー ({response.status_code}): {response.text}"
                )
                return None

            response.raise_for_status()
            token_info = response.json()
            self.access_token = token_info.get("access_token")
            # 有効期限から60秒引いて、余裕を持たせる
            self.token_expiry = time.time() + token_info.get("expires_in", 3600) - 60
            return self.access_token
        except requests.exceptions.RequestException as e:
            print(f"-> ❌ トークン取得エラー: {e}")
            return None

    def fetch_all_advertiser_mids(self, stdout=print) -> Set[str]:
        """Advertisers APIを叩いて、契約している全マーチャントIDのセットを動的に取得する。"""
        token = self._get_access_token()
        if not token:
            stdout("-> ❌ 広告主リスト取得のためのトークン取得に失敗しました。")
            return set()

        # API通信は 'Bearer {token}' でOK
        headers = {"Authorization": f"Bearer {token}", "Accept": "application/xml"}

        # アフィリエイトID（アカウントID）を mid パラメータとして追加
        params = {"mid": self.account_id}

        stdout("-> Advertisers APIを呼び出し中...")

        try:
            # MIDリスト取得APIを呼び出し
            response = requests.get(
                self.advertiser_url, headers=headers, params=params, timeout=30
            )
            response.raise_for_status()
            
            if "error" in response.text.lower() or "<ErrorID>" in response.text:
                stdout(f"-> ❌ Advertisers APIエラーレスポンス: {response.text}")
                return set()

            # レスポンスの解析
            parsed_dict = xmltodict.parse(response.content)

            result = parsed_dict.get("result", {})
            midlist = result.get("midlist", {})
            advertisers_raw = midlist.get("merchant")

            if advertisers_raw is None:
                stdout(
                    "-> ⚠️ Advertisers APIから広告主データが見つかりませんでした。（提携広告主なし？）"
                )
                return set()

            # リストまたは単一辞書を処理
            advertisers = (
                [advertisers_raw]
                if isinstance(advertisers_raw, dict)
                else advertisers_raw
            )

            mids = set(adv.get("mid") for adv in advertisers if adv.get("mid"))

            stdout(
                f"-> ✅ Advertisers APIから {len(mids)} 件の広告主MIDを正常に取得しました。"
            )
            return mids

        except requests.exceptions.RequestException as e:
            stdout(f"-> ❌ Advertisers API通信エラー: {e}")
            return set()
        except Exception as e:
            stdout(f"-> ❌ Advertisers APIデータ処理エラー: {e}")
            return set()

    def fetch_products_by_mid(
        self, mid: str, keyword: Optional[str] = None, stdout=print, debug_xml_limit: int = 0
    ) -> Optional[List[Dict[str, Any]]]:
        """指定されたMIDの商品データをAPIからページングしてすべて取得する。（ただし最大5,000件）"""
        token = self._get_access_token()
        if not token:
            return None

        headers = {"Authorization": f"Bearer {token}", "Accept": "application/xml"}
        all_products = []
        total_matches = -1
        current_page = 1
        total_pages = 1

        # 🚨 修正: 5,000件の取得上限に基づく最大ページ数を計算
        max_limit_pages = math.ceil(MAX_API_PRODUCTS_LIMIT / MAX_RESULTS_PER_PAGE) 

        def _extract_price(price_item):
            if price_item is None:
                return "N/A"
            # price_itemが辞書の場合、#textキーから値を取得
            if isinstance(price_item, dict):
                # priceの'#text'から値を取得し、Noneの場合は'N/A'とする
                return price_item.get("#text") or "N/A"
            # price_itemが直接値（文字列など）の場合
            return str(price_item)

        while total_matches == -1 or current_page <= total_pages:
            try:
                params = {"mid": mid, "max": MAX_RESULTS_PER_PAGE, "page": current_page}
                if keyword:
                    params["keyword"] = keyword

                response = requests.get(
                    self.product_search_url, headers=headers, params=params, timeout=30
                )
                response.raise_for_status()

                # Raw XML強制出力のためのデバッグコード（ページ制限付き）
                if debug_xml_limit > 0 and current_page <= debug_xml_limit:
                    sys.stdout.write(f"--- Raw XML (MID: {mid}, Page: {current_page}) ---\n")
                    sys.stdout.write(response.text + "\n")
                    sys.stdout.write("--- End Raw XML ---\n")


                if "error" in response.text.lower() or "<ErrorID>" in response.text:
                    stdout(
                        f"-> ❌ APIエラーレスポンス (MID: {mid}, Page: {current_page}): {response.text}"
                    )
                    return None

                parsed_dict = xmltodict.parse(response.content)

                result = parsed_dict.get("result", {})
                
                # merchantnameをレスポンス全体から抽出する (フォールバックとしてmidを使用)
                default_merchant_name = result.get("merchantname", mid) 


                if total_matches == -1:
                    total_matches_str = result.get("TotalMatches", "0")
                    total_matches = int(total_matches_str)
                    
                    calculated_total_pages = math.ceil(total_matches / MAX_RESULTS_PER_PAGE)
                    calculated_total_pages = max(1, calculated_total_pages)
                    
                    # 5,000件の取得上限に基づいて、最終的な総ページ数 (total_pages) を決定
                    total_pages = min(calculated_total_pages, max_limit_pages)

                    stdout(
                        f"  -> 総マッチ数 (API報告): {total_matches:,} 件."
                        f" 取得上限: {MAX_API_PRODUCTS_LIMIT:,} 件."
                        f" 最終取得ページ数: {total_pages} ページ."
                    )
                    if total_matches == 0:
                        return []

                items_raw = result.get("item")
                if items_raw is None:
                    # TotalMatches > 0 だがアイテムがない場合 (最終ページを超過した可能性もあるが、通常はここで break)
                    break 

                items = [items_raw] if isinstance(items_raw, dict) else items_raw

                for item in items:
                    # カテゴリデータを安全に抽出
                    category_data = item.get("category", {})
                    primary_cat_raw = category_data.get("primary", "")
                    secondary_cat_raw = category_data.get("secondary", "")

                    primary_cat_text = str(primary_cat_raw).strip()
                    secondary_cat_text = str(secondary_cat_raw).strip()
                    
                    if primary_cat_text.lower() == 'none': primary_cat_text = None
                    if secondary_cat_text.lower() == 'none': secondary_cat_text = None

                    # description (short/long) を抽出する
                    description_data = item.get("description", {})
                    short_desc_raw = description_data.get("short", "")
                    long_desc_raw = description_data.get("long", "")

                    short_description = str(short_desc_raw).strip() if short_desc_raw else None
                    long_description = str(long_desc_raw).strip() if long_desc_raw else None

                    # 商品レベルのmerchantnameを優先し、なければデフォルト値を使用
                    current_merchant_name = str(item.get("merchantname", default_merchant_name)).strip()


                    all_products.append(
                        {
                            "product_id": item.get("productid", item.get("sku", "N/A")),
                            "manufacturer_id": item.get("mid", mid),
                            "product_name": item.get("productname", "N/A"),
                            "sku": item.get("sku", "N/A"),
                            "price": _extract_price(
                                item.get("saleprice", item.get("price"))
                            ),
                            "product_url": item.get("linkurl", "N/A"),
                            "image_url": item.get("imageurl", "N/A"),
                            "primary_category_text": primary_cat_text,
                            "secondary_category_text": secondary_cat_text, 
                            "short_description_text": short_description,
                            "long_description_text": long_description,
                            # 修正: 抽出した merchantname を追加
                            "manufacturer_name": current_merchant_name,
                        }
                    )

                stdout(
                    f"  -> ページ {current_page}/{total_pages} 処理完了. (現時点合計: {len(all_products):,} 件)"
                )

                if current_page >= total_pages:
                    break

                current_page += 1
                time.sleep(0.5)

            except requests.exceptions.RequestException as e:
                stdout(f"-> ❌ API通信エラー (MID: {mid}, Page: {current_page}): {e}")
                return None
            except Exception as e:
                stdout(
                    f"-> ❌ データ処理エラー (MID: {mid}, Page: {current_page}): {e}"
                )
                return None

        return all_products


# ==============================================================================
# Django 管理コマンドクラス (API検索結果のDB投入)
# ==============================================================================


class Command(BaseCommand):
    help = "LinkShare APIから特定マーチャントの全商品を取得し、DBにUPSERTします。"

    def add_arguments(self, parser):
        parser.add_argument(
            "--mid",
            type=str,
            required=True,
            help="商品を取得するマーチャントID (MID) を指定します。",
        )
        parser.add_argument(
            "--keyword",
            type=str,
            default=None,
            help="商品検索APIで使用するキーワードを指定します（全量取得の場合は推奨しません）。",
        )
        # TRUNCATEオプションを定義
        parser.add_argument(
            "--truncate",
            action="store_true",
            help="Product, PrimaryCategory, ProductCategory の全データを削除してから処理を開始します。",
        )
        # デバッグ用フラグを追加
        parser.add_argument(
            "--debug-xml-limit",
            type=int,
            default=0,
            help="Raw XML出力を制限するページ数を指定します。0または負の値で全ページを出力します。（例: 5）",
        )


    @staticmethod
    def get_master_mids(stdout=print) -> Set[str]:
        """
        LinkShareに存在する全MIDのマスターリストをAdvertisers APIから動的に取得し返す (リストA)。
        """
        fetcher = LinkshareApiFetcher()
        # 動的にMIDリストを取得
        return fetcher.fetch_all_advertiser_mids(stdout=stdout)

    # データを空にするメソッド（全テーブル一括TRUNCATE CASCADEを使用）
    def _truncate_tables(self):
        """
        Product, PrimaryCategory, ProductCategory の全データを、生SQLのTRUNCATEで高速に削除する。
        """
        self.stdout.write(self.style.WARNING("⚠️ データベースの TRUNCATE 処理を開始します..."))
        
        # モデルのテーブル名を取得
        pc_table = ProductCategory._meta.db_table
        p_table = Product._meta.db_table
        c_table = PrimaryCategory._meta.db_table

        # 全テーブルをリスト化し、カンマ区切り文字列に結合
        tables_to_truncate = [pc_table, p_table, c_table]
        table_list = ", ".join(tables_to_truncate)

        self.stdout.write(f"-> 削除対象テーブル: {table_list}")

        try:
            # connection.cursor() を使用して生SQLを実行
            with connection.cursor() as cursor:
                # 単一コマンドで全テーブルをTRUNCATEし、CASCADEで制約を無視する
                sql = f"TRUNCATE TABLE {table_list} RESTART IDENTITY CASCADE;"
                cursor.execute(sql)
                
                self.stdout.write(self.style.NOTICE(f"  -> {table_list} をTRUNCATEしました。"))

            self.stdout.write(self.style.SUCCESS("✅ TRUNCATE 完了: 全テーブルのデータが削除されました。"))

        except Exception as e:
            self.stderr.write(self.style.ERROR(f'❌ TRUNCATE処理中にデータベースエラーが発生しました: {e}'))
            raise e # エラー時は処理を中止させるため再スロー


    def handle(self, *args, **options):
        mid = options["mid"]
        keyword = options["keyword"]
        should_truncate = options["truncate"]
        debug_xml_limit = options["debug_xml_limit"] 


        # TRUNCATE処理の実行
        if should_truncate:
            self._truncate_tables()
            if mid == '00000':
                return

        self.stdout.write(
            self.style.NOTICE(
                f"--- LinkShare APIからの商品データ取得とDB投入を開始 (MID: {mid}) ---"
            )
        )

        fetcher = LinkshareApiFetcher()

        self.stdout.write(
            self.style.NOTICE(
                f'API検索中... (Keyword: {keyword or "なし"}, 最大 {MAX_API_PRODUCTS_LIMIT:,} 件まで取得)'
            )
        )

        products_data = fetcher.fetch_products_by_mid(
            mid=mid, keyword=keyword, stdout=self.stdout.write, debug_xml_limit=debug_xml_limit
        )

        if products_data is None:
            self.stderr.write(
                self.style.ERROR("❌ APIからのデータ取得に失敗しました。")
            )
            return

        if not products_data:
            self.stdout.write(
                self.style.WARNING("⚠️ APIから商品データが見つかりませんでした。")
            )
            return

        self.stdout.write(
            self.style.SUCCESS(
                f"✅ 合計 {len(products_data):,} 件の商品データを取得しました。DBへの投入を開始します。"
            )
        )

        inserted_count = 0
        updated_count = 0

        # 2. データベースへのUPSERT処理
        try:
            with transaction.atomic():
                for product_data in products_data:

                    price_value = (
                        product_data["price"].replace(",", "")
                        if product_data["price"] != "N/A"
                        else None
                    )

                    try:
                        price_float = float(price_value) if price_value else None
                    except ValueError:
                        price_float = None

                    # descriptionフィールドの値を選択する
                    description_to_save = None
                    if product_data.get("long_description_text"):
                        description_to_save = product_data["long_description_text"]
                    elif product_data.get("short_description_text"):
                        description_to_save = product_data["short_description_text"]

                    defaults = {
                        "product_name": product_data["product_name"],
                        "price": price_float,
                        "product_url": product_data["product_url"],
                        "image_url": product_data["image_url"],
                        "product_id": product_data["product_id"],
                        
                        "description": description_to_save, 

                        # 修正: manufacturer_name を DBに直接マッピング
                        "manufacturer_name": product_data["manufacturer_name"], 

                        "primary_category_text": product_data["primary_category_text"],
                        "sub_category_text": product_data["secondary_category_text"], 
                    }


                    # ProductのUPSERT
                    product_obj, created = Product.objects.update_or_create(
                        manufacturer_id=product_data["manufacturer_id"],
                        sku=product_data["sku"],
                        defaults=defaults,
                    )

                    # 共通カテゴリ処理関数を呼び出す
                    process_categories_for_product(
                        product_data["primary_category_text"],
                        product_data["secondary_category_text"],
                        product_data["manufacturer_name"], # 修正: manufacturer_nameを追加
                        product_obj,
                    )

                    if created:
                        inserted_count += 1
                    else:
                        updated_count += 1
                    
                    if (inserted_count + updated_count) % 1000 == 0:
                          self.stdout.write(f" -> 処理済み商品 {(inserted_count + updated_count):,} 件...")


            self.stdout.write(
                self.style.SUCCESS(
                    f"\n🎉 DB投入完了: 新規作成 {inserted_count:,} 件, 更新 {updated_count:,} 件。"
                )
            )

        except Exception as e:
            self.stderr.write(
                self.style.ERROR(f"❌ DB投入中にエラーが発生しました: {e}")
            )
            return

        self.stdout.write(self.style.NOTICE("--- 処理を終了します ---"))


# ==============================================================================
# API単体テスト用エントリーポイント (デバッグ専用)
# ==============================================================================

if __name__ == "__main__":
    print("--- API単体テストを開始します ---")

    fetcher = LinkshareApiFetcher()

    # 1. アクセストークン取得のテスト
    print("\n[テスト 1/2] アクセストークン取得テスト:")
    token = fetcher._get_access_token()

    if token:
        print(
            f"-> ✅ トークン取得成功: {token[:10]}... (有効期限: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(fetcher.token_expiry))})"
        )
    else:
        print(
            "-> ❌ トークン取得失敗。Client ID/Secretまたは認証フローを確認してください。"
        )
        sys.exit(1)

    # 2. Advertisers API (全MIDリスト取得) のテスト
    print("\n[テスト 2/2] Advertisers API呼び出しテスト:")
    mids = fetcher.fetch_all_advertiser_mids(stdout=print)

    if mids:
        print(f"-> ✅ MIDリスト取得成功。総MID数: {len(mids)} 件")
        print(f"-> サンプルMID: {list(mids)[:5]}")
    else:
        print(
            "-> ❌ MIDリスト取得失敗。Advertisers APIのURLまたは認証を確認してください。"
        )

    print("\n--- API単体テストを終了します ---")