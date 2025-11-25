"""
================================================================================
📜 スクリプトの目的と概要 (Mission Statement) 📜
================================================================================

1. 【主目的】ステージングテーブル (ProductFtpStaging) に格納されている、
    FTPから取得・整形済みの製品データを読み込む。

2. 【データ投入】読み込んだデータを最終マスタテーブル (Product) へ一括で
    投入・更新（Upsert：bulk_create(update_conflicts=True)を使用）する。

3. 【OOM対策】メモリ消費を抑えるため、ステージングデータをイテレータで取得し、
    Productモデルへの投入はチャンク単位で行う。

4. 【データライフサイクル管理】
    - 投入が完了した ProductFtpStaging のレコードは、処理済みとして削除する。
================================================================================
"""
import logging
from typing import Dict, Any

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

# データベースモデルのインポート (実際のモデルを想定)
from data.models import Product, ProductFtpStaging 

# ----------------------------------------------------------------------
# 定数
# ----------------------------------------------------------------------
CHUNK_SIZE = 5000 # 一度にDBへ投入するバッチサイズ
LOGGER = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# Django 管理コマンドクラス
# ----------------------------------------------------------------------
class Command(BaseCommand):
    help = 'ProductFtpStagingテーブルからProductマスタテーブルに製品データをマージ（Upsert）します。'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.total_staged_records = 0
        self.total_upserted_products = 0
        self.product_batch = []
        self.staged_ids_to_delete = [] # マージ成功後に削除するIDリスト

    # ----------------------------------------------------------------------
    # 1. メイン実行ロジック (handle)
    # ----------------------------------------------------------------------
    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("--- FTPステージングからProductマスタへのマージ処理を開始します ---"))
        try:
            self._process_staged_data()
            self._generate_final_report()
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"致命的なエラーが発生し、処理が中断しました: {e}"))
            LOGGER.error(f"致命的エラー: {e}", exc_info=True)


    # ----------------------------------------------------------------------
    # 2. ステージングデータの処理とチャンク投入
    # ----------------------------------------------------------------------
    def _process_staged_data(self):
        """ProductFtpStagingのデータをチャンクで取得し、Productへマージする"""

        # OOM対策: 全件取得＆イテレータでストリーム処理
        staged_data_queryset = ProductFtpStaging.objects.all().iterator()
        
        self.stdout.write(f"🔍 ProductFtpStaging からデータをストリーム取得中... (チャンクサイズ: {CHUNK_SIZE})")

        for staged_record in staged_data_queryset:
            self.total_staged_records += 1
            
            try:
                # 1. Productモデルインスタンスの生成に必要なデータ辞書を作成
                product_data = self._map_staging_to_product(staged_record)
                
                # 2. バッチに蓄積
                self.product_batch.append(Product(**product_data))
                self.staged_ids_to_delete.append(staged_record.id) # 成功したら削除

                # 3. チャンクサイズに達したらUpsertを実行
                if len(self.product_batch) >= CHUNK_SIZE:
                    self._perform_bulk_upsert()
                    self.product_batch = []
                    self.staged_ids_to_delete = []
                    
            except Exception as e:
                self.stderr.write(self.style.ERROR(f"❌ ID {staged_record.id}: マージ中に予期せぬエラー: {e}"))
                # このレコードはスキップされるが、Stagingに残るため、エラーを調査する必要がある

        # 4. 残りのバッチを処理
        if self.product_batch:
            self._perform_bulk_upsert()

        self.stdout.write(self.style.SUCCESS("✅ Stagingデータの処理と Product へのマージが完了しました。"))


    # ----------------------------------------------------------------------
    # 3. ProductFtpStagingからProductモデルへのマッピング (スキーマ確定)
    # ----------------------------------------------------------------------
    def _map_staging_to_product(self, staging_instance: ProductFtpStaging) -> Dict[str, Any]:
        """Stagingモデルのインスタンスから、Productモデルに必要なデータ辞書を作成する"""
        
        # 🚨 最終確定: ProductテーブルのマーチャントIDフィールドは manufacturer_id
        data = {
            # ユニークキー (画像より確定)
            'manufacturer_id': getattr(staging_instance, 'manufacturer_id', None), 
            'product_id': getattr(staging_instance, 'product_id', None),
            
            # データフィールド (ProductFtpStagingとProductはスキーマがほぼ同じ前提)
            'product_name': getattr(staging_instance, 'product_name', None),
            'manufacturer_name': getattr(staging_instance, 'manufacturer_name', None),
            'product_url': getattr(staging_instance, 'product_url', None),
            'image_url': getattr(staging_instance, 'image_url', None),
            'description': getattr(staging_instance, 'description', None),
            'price': getattr(staging_instance, 'price', None),
            'original_price': getattr(staging_instance, 'original_price', None),
            'primary_category_text': getattr(staging_instance, 'primary_category_text', None),
            'coupon_code': getattr(staging_instance, 'coupon_code', None),
            'coupon_details': getattr(staging_instance, 'coupon_details', None),
            'start_date': getattr(staging_instance, 'start_date', None),
            'end_date': getattr(staging_instance, 'end_date', None),
            'keywords': getattr(staging_instance, 'keywords', None),
            'sku': getattr(staging_instance, 'sku', None),
            'maker_name': getattr(staging_instance, 'maker_name', None),
            'main_category_name': getattr(staging_instance, 'main_category_name', None),
            'sub_category_text': getattr(staging_instance, 'sub_category_text', None),
            
            # 最終更新日時
            'updated_at': timezone.now(),
        } 
        
        return data

    # ----------------------------------------------------------------------
    # 4. バッチUpsertとStagingデータ削除
    # ----------------------------------------------------------------------
    def _perform_bulk_upsert(self):
        """Productテーブルへの一括Upsertと、ProductFtpStagingの削除をトランザクション内で行う"""
        
        upserted_count = 0
        products_to_upsert = self.product_batch
        staged_ids_to_delete = self.staged_ids_to_delete
        
        if not products_to_upsert: return

        try:
            with transaction.atomic():
                # 1. ProductテーブルへのUpsert
                Product.objects.bulk_create(
                    products_to_upsert, 
                    batch_size=CHUNK_SIZE, 
                    update_conflicts=True,
                    # 🚨 最終確定: unique_fields は 'product_id' と 'manufacturer_id'
                    unique_fields=['product_id', 'manufacturer_id'], 
                    update_fields=[
                        'product_name', 'product_url', 'image_url', 'description', 'price', 
                        'original_price', 'main_category_name', 'sub_category_text', 
                        'maker_name', 'manufacturer_name', 'sku', 'updated_at',
                        'primary_category_text', 'coupon_code', 'coupon_details',
                        'start_date', 'end_date', 'keywords' 
                    ] # 更新されるフィールドを指定
                )
                upserted_count = len(products_to_upsert)
                self.total_upserted_products += upserted_count

                # 2. ProductFtpStagingの処理済みレコードを削除
                deleted_count, _ = ProductFtpStaging.objects.filter(id__in=staged_ids_to_delete).delete()

                self.stdout.write(self.style.NOTICE(f"-> DBコミット: Product {upserted_count} 件投入/更新, Staging {deleted_count} 件を削除。"))

        except Exception as e:
            self.stderr.write(self.style.ERROR(f"致命的なDBコミットエラーが発生しました。トランザクションはロールバックされました: {e}"))
            LOGGER.error(f"Bulk Upsert/Staging削除エラー: {e}", exc_info=True)
            pass
            
    # ----------------------------------------------------------------------
    # 5. 最終レポート
    # ----------------------------------------------------------------------
    def _generate_final_report(self):
        self.stdout.write(self.style.NOTICE("\n--- 最終マージ処理レポート ---\n"))
        
        self.stdout.write(f"ProductFtpStaging から処理対象とした総件数: {self.total_staged_records:,} 件")
        self.stdout.write(f"Product マスタへの合計投入/更新件数: {self.total_upserted_products:,} 件")
        
        if self.total_staged_records != self.total_upserted_products:
            error_count = self.total_staged_records - self.total_upserted_products
            self.stdout.write(self.style.WARNING(f"⚠️ マージ/スキップされた件数がステージング総件数と一致しません。{error_count:,} 件の差分が発生しました（ユニークキー重複か予期せぬエラー）。"))
        else:
             self.stdout.write(self.style.SUCCESS("✅ 全てのステージングデータが正常にマージされました。"))
             
        self.stdout.write("\n--- マージ処理を終了します ---")