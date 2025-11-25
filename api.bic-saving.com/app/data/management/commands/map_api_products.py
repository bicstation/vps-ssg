"""
================================================================================
📜 スクリプトの目的と概要 (Mission Statement) 📜
================================================================================

1. 【主目的】データベースの**ApiRawData**テーブルに格納されている、未加工のJSONデータを読み込む。
   
2. 【データ処理】複雑なネスト構造を持つAPI JSONデータ（価格オブジェクト、カテゴリ構造など）を解析し、
   ビジネスロジックに基づいて**Product**マスタテーブルのスキーマに正確にマッピング・整形（クレンジング）する。

3. 【パフォーマンス/OOM対策】
   - 大容量のRawデータを一度にメモリに読み込まず、イテレータ（ストリーム）でチャンク（バッチ）単位で取得する。
   - ORMの`.values()`と`.iterator()`を組み合わせてメモリ消費を最小化する。
   - マッピングが完了した製品データを**Product**マスタテーブルへ一括で投入・更新（**Upsert**：Djangoのbulk_create(update_conflicts=True)を使用）する。

4. 【データライフサイクル管理】
   - 投入が完了した**ApiRawData**のレコードは、**is_processed**フラグを立てて処理済みとしてマークする。

================================================================================
"""
import json
import logging
from datetime import datetime
from decimal import Decimal
from dateutil import parser as date_parser 

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import JSONField 
from django.utils import timezone

# 🚨 【重要】この行を実際のモデルインポートパスに修正してください 🚨
# ----------------------------------------------------------------------
from data.models import Product, ApiRawData 
# ----------------------------------------------------------------------

# ----------------------------------------------------------------------
# 定数
# ----------------------------------------------------------------------
CHUNK_SIZE = 5000 # 一度にDBから取得・投入するバッチサイズ
LOGGER = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# Django 管理コマンドクラス
# ----------------------------------------------------------------------
class Command(BaseCommand):
    help = 'ApiRawDataテーブルの生JSONデータを読み込み、Productマスタテーブルにマッピング・投入（Upsert）します。'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.total_processed_raw = 0
        self.total_upserted_products = 0
        self.total_error_records = 0
        self.raw_data_ids_to_mark = []
        self.product_batch = []

    # ----------------------------------------------------------------------
    # 1. メイン実行ロジック (handle)
    # ----------------------------------------------------------------------
    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("--- API RawData から Product へのマッピング処理を開始します ---"))
        try:
            self._process_raw_data()
            self._generate_final_report()
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"致命的なエラーが発生し、処理が中断しました: {e}"))
            raise CommandError(f"処理中断: {e}")
        
    # ----------------------------------------------------------------------
    # 2. Rawデータの処理とチャンク投入 (OOM対策の核心)
    # ----------------------------------------------------------------------
    def _process_raw_data(self):
        """ApiRawDataをチャンクで取得し、マッピングとUpsertを行う"""
        
        # OOM対策: .values('id', 'raw_json')で必要なフィールドのみを取得し、イテレータでストリーム処理
        raw_data_queryset = ApiRawData.objects.filter(is_processed=False).order_by('id').values('id', 'raw_json').iterator()
        
        self.stdout.write(f"🔍 未処理の ApiRawData をストリーム取得中... (チャンクサイズ: {CHUNK_SIZE})")

        for raw_record in raw_data_queryset:
            self.total_processed_raw += 1
            
            # idとraw_jsonを安全に取得
            if isinstance(raw_record, dict):
                record_id = raw_record.get('id', 'N/A')
                json_data = raw_record.get('raw_json', {})
            else:
                record_id = getattr(raw_record, 'id', 'N/A')
                json_data = getattr(raw_record, 'raw_json', {})

            # 🔥 修正箇所: json_dataが文字列の場合はパースする
            if isinstance(json_data, str):
                try:
                    json_data = json.loads(json_data)
                except json.JSONDecodeError as jde:
                    self.stderr.write(self.style.ERROR(f"❌ ID {record_id}: JSONパースエラー (このレコードはスキップ): {jde}"))
                    self.total_error_records += 1
                    continue # 処理をスキップして次のレコードへ
                except Exception as e:
                    self.stderr.write(self.style.ERROR(f"❌ ID {record_id}: データロード中に予期せぬエラー (このレコードはスキップ): {e}"))
                    self.total_error_records += 1
                    continue
            
            # json_dataがNoneだった場合のフォールバックを確保
            if json_data is None:
                json_data = {}

            try:
                # 1. マッピングと検証
                mapped_product_data = self._map_json_to_product(json_data)
                
                # 2. バッチに蓄積
                self.product_batch.append(Product(**mapped_product_data))
                self.raw_data_ids_to_mark.append(record_id)
                
                # 3. チャンクサイズに達したらUpsertを実行
                if len(self.product_batch) >= CHUNK_SIZE:
                    self._perform_bulk_upsert()
                    self.product_batch = []
                    self.raw_data_ids_to_mark = []
                    
            except ValueError as ve:
                self.stderr.write(self.style.WARNING(f"⚠️ ID {record_id}: マッピングスキップ (必須フィールド欠落): {ve}"))
                self.total_error_records += 1
            except Exception as e:
                # 'str' object has no attribute 'get'以外のマッピングロジック内のエラーを補足
                self.stderr.write(self.style.ERROR(f"❌ ID {record_id}: 予期せぬ処理エラー: {e}"))
                self.total_error_records += 1

        # 4. 残りのバッチを処理
        if self.product_batch:
            self._perform_bulk_upsert()
        
        self.stdout.write(self.style.SUCCESS("✅ RawData の処理と Upsert が完了しました。"))

# ----------------------------------------------------------------------
    # 3. JSONデータからProductモデルへのマッピングロジック (コア機能)
    # ----------------------------------------------------------------------
    def _map_json_to_product(self, data):
        """生JSONデータから、Productモデルのフィールドに必要なデータをマッピング・整形する"""
        
        # ヘルパー関数: ネストされた辞書からの安全な値の取得
        def safe_get_nested(obj, keys, default=None):
            current = obj
            try:
                for key in keys:
                    # objがNoneでないことを確認しながらアクセス
                    current = current.get(key)
                    if current is None: return default
                return current
            except (AttributeError, TypeError): return default

        # ヘルパー関数: 価格文字列からDecimalへの変換
        def safe_to_decimal(price_obj):
            price_str = safe_get_nested(price_obj, ['#text'])
            try:
                if price_str is None: return None
                cleaned = str(price_str).replace(',', '').strip()
                return Decimal(cleaned) if cleaned else None
            except Exception: return None
        
        # ------------------
        # データの抽出と検証 (JSONキーに基づいて修正)
        # ------------------
        
        # ユニークキー (必須フィールド)
        product_id = str(data.get('linkid'))
        manufacturer_id = str(data.get('mid'))
        manufacturer_name_val = data.get('merchantname') # MerchantSourceの名称
        
        if not product_id or not manufacturer_id:
             raise ValueError("linkid または mid がJSONデータ内に見つかりません。")

        # カテゴリ情報の整形
        main_category = safe_get_nested(data, ['category', 'primary'])
        secondary_category = safe_get_nested(data, ['category', 'secondary'])
        
        primary_category_text_val = f"{main_category} > {secondary_category}" if main_category and secondary_category else (main_category or secondary_category)
        sub_category_text_val = secondary_category

        # 価格の抽出
        sale_price_obj = data.get('saleprice', {})
        original_price_obj = data.get('price', {})
        
        sale_price = safe_to_decimal(sale_price_obj)
        original_price = safe_to_decimal(original_price_obj)
        currency = safe_get_nested(sale_price_obj, ['@currency']) or safe_get_nested(original_price_obj, ['@currency']) or 'JPY'

        # ------------------
        # Productモデルへのマッピング
        # ------------------
        return {
            'product_id': product_id,
            'manufacturer_id': manufacturer_id,
            
            'product_name': data.get('productname'),
            'manufacturer_name': data.get('merchantname'),
            
            # ✅ maker_name の定義 (manufacturer_nameをフォールバック)
            'maker_name': safe_get_nested(data, ['maker_name']) or manufacturer_name_val,
            
            'sku': data.get('sku'),
            
            'product_url': data.get('linkurl'),
            'image_url': data.get('imageurl'),
            'description': safe_get_nested(data, ['description', 'short']), # short descriptionを使用
            
            'price': sale_price,
            'original_price': original_price,
            'currency': currency,
            
            'primary_category_text': primary_category_text_val,
            'main_category_name': main_category,
            'sub_category_text': sub_category_text_val,
            
            # 🚨 以前あった重複行 'maker_name': None, は完全に削除されました。
        }

    # ----------------------------------------------------------------------
    # 4. バッチUpsertとRawData更新
    # ----------------------------------------------------------------------
    def _perform_bulk_upsert(self):
        """Productテーブルへの一括Upsertと、ApiRawDataの処理済みフラグ更新をトランザクション内で行う"""
        
        upserted_count = 0
        products_to_upsert = self.product_batch
        raw_data_ids_to_mark = self.raw_data_ids_to_mark
        
        if not products_to_upsert: return

        try:
            with transaction.atomic():
                # 1. ProductテーブルへのUpsert
                Product.objects.bulk_create(
                    products_to_upsert, 
                    batch_size=CHUNK_SIZE, 
                    update_conflicts=True,
                    unique_fields=['product_id', 'manufacturer_id'], # 💡 ユニークキーを指定
                    update_fields=[
                        'product_name', 'product_url', 'image_url', 'description', 'price', 
                        'original_price', 'main_category_name', 'sub_category_text', 
                        'maker_name', 'manufacturer_name', 'sku' 
                    ] # 更新されるフィールドを指定
                )
                upserted_count = len(products_to_upsert)
                self.total_upserted_products += upserted_count

                # 2. ApiRawDataの処理済みフラグを更新
                ApiRawData.objects.filter(id__in=raw_data_ids_to_mark).update(
                    is_processed=True, 
                    processed_at=timezone.now()
                )
                
                self.stdout.write(self.style.NOTICE(f"-> DBコミット: Product {upserted_count} 件投入/更新, ApiRawData {len(raw_data_ids_to_mark)} 件を処理済みに更新。"))

        except Exception as e:
            self.stderr.write(self.style.ERROR(f"致命的なDBコミットエラーが発生しました。トランザクションはロールバックされました: {e}"))
            LOGGER.error(f"Bulk Upsert/RawData更新エラー: {e}", exc_info=True)
            pass
            
    # ----------------------------------------------------------------------
    # 5. 最終レポート
    # ----------------------------------------------------------------------
    def _generate_final_report(self):
        self.stdout.write(self.style.NOTICE("\n--- 最終マッピング処理レポート ---\n"))
        
        self.stdout.write(f"処理対象とした ApiRawData 総件数: {self.total_processed_raw:,} 件")
        self.stdout.write(f"Product マスタへの合計投入/更新件数: {self.total_upserted_products:,} 件")
        
        if self.total_error_records > 0:
            self.stdout.write(self.style.WARNING(f"⚠️ 処理中にスキップされたエラーレコード: {self.total_error_records:,} 件"))
        else:
             self.stdout.write(self.style.SUCCESS("✅ 全ての RawData が正常に処理されました。"))
             
        self.stdout.write("\n--- マッピング処理を終了します ---")

