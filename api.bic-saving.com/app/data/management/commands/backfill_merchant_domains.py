# data/management/commands/backfill_merchant_domains.py

from django.core.management.base import BaseCommand
from django.db import connection, transaction
from data.models import MerchantSource
from tqdm import tqdm # 処理進捗を表示するためにtqdmライブラリをインポート（任意）

class Command(BaseCommand):
    help = 'Productテーブルのデータに基づき、MerchantSourceテーブルにドメイン名を設定します。'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('--- [MerchantSourceドメイン名設定処理開始] ---'))
        
        updated_count = 0
        
        # 1. Productテーブルから、ユニークな(manufacturer_id, domain_name)のペアを効率的に抽出
        self.stdout.write("ProductテーブルからMIDとDomainのユニークなペアを抽出中...")
        mid_domain_map = {}
        
        try:
            with connection.cursor() as cursor:
                # SQLを使って、ドメイン名が設定されているProductからユニークなMIDとDomainを取得
                cursor.execute("""
                    SELECT DISTINCT manufacturer_id, domain_name 
                    FROM data_product 
                    WHERE domain_name IS NOT NULL AND manufacturer_id IS NOT NULL;
                """)
                
                # 結果を辞書に格納: {MID: Domain}
                # 注意: 複数のドメインが同じMIDに紐づく場合（稀）は、最後に処理されたペアが残ります。
                for mid, domain in cursor.fetchall():
                    mid_domain_map[mid] = domain
        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"データベースからの抽出中にエラーが発生しました: {e}"))
            return

        self.stdout.write(f"抽出されたユニークなMID-Domainペアの数: {len(mid_domain_map)}")
        
        if not mid_domain_map:
            self.stdout.write(self.style.WARNING("抽出されたペアがありませんでした。Productテーブルのdomain_nameが空でないか確認してください。"))
            return
            
        # 2. MerchantSourceテーブルをバルク更新
        merchants_to_update = []
        
        # MerchantSourceテーブルを、抽出したMIDキーを対象にフィルタリング
        # tqdmを使用して進捗を表示 (tqdmがインストールされていない場合は削除してください)
        merchants = MerchantSource.objects.filter(merchant_id__in=mid_domain_map.keys())
        
        with transaction.atomic():
            self.stdout.write("MerchantSourceテーブルを更新中...")
            for merchant in tqdm(merchants, total=merchants.count(), desc="更新処理"):
                mid = merchant.merchant_id
                new_domain = mid_domain_map.get(mid)
                
                if new_domain and merchant.domain_name != new_domain:
                    merchant.domain_name = new_domain
                    merchants_to_update.append(merchant)
            
            # データベースへの書き込みは一度のクエリで完了 (バルク更新)
            if merchants_to_update:
                MerchantSource.objects.bulk_update(merchants_to_update, ['domain_name'])
                updated_count = len(merchants_to_update)
            
        self.stdout.write(self.style.SUCCESS(f'    -> 完了。合計 {updated_count}件のMerchantSourceレコードにdomain_nameを設定しました。'))
        self.stdout.write(self.style.SUCCESS('--- [MerchantSourceドメイン名設定処理完了] ---'))