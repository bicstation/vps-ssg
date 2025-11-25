# /var/www/api.bic-saving.com/app/data/management/commands/calculate_category_counts.py

import os
from django.core.management.base import BaseCommand
from django.db.models import Count, F
from django.db import transaction

# PrimaryCategory のみインポート
from data.models import PrimaryCategory 

class Command(BaseCommand):
    help = 'PrimaryCategoryの商品数を集計し、DBのproduct_countフィールドを更新します。'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('--- カテゴリ商品数集計を開始 ---'))

        # ===============================================
        # 1. PrimaryCategory (統合カテゴリ) の集計と更新
        # ===============================================
        self.stdout.write('▶ カテゴリの商品数を集計中...')
        
        # 修正済み: 正しいリレーション名 'productcategory' を使用し、
        # その外部キーID 'product_id' を明示的に distinct=True でカウントします。
        primary_counts = PrimaryCategory.objects.annotate(
            count=Count('productcategory__product_id', distinct=True) 
        ).values('id', 'count')

        updated_count = 0
        
        # バルクアップデートの効率化
        updates = []
        for item in primary_counts:
            # カウントが0より大きいカテゴリのみを更新対象とする
            if item['count'] > 0: 
                # 更新が必要なレコードのIDとカウントを保持
                updates.append(
                    PrimaryCategory(id=item['id'], product_count=item['count'])
                )

        self.stdout.write(f'-> 集計結果に基づき、{len(updates):,} 件のカテゴリレコードを更新します。')

        try:
            with transaction.atomic():
                # bulk_update を使用して一度に更新
                PrimaryCategory.objects.bulk_update(updates, ['product_count'])
                updated_count = len(updates)
            
            # 最終レポートに必要な行を正確に出力
            self.stdout.write(self.style.SUCCESS(f'✅ PrimaryCategory: {updated_count:,} 件のレコードを更新しました。'))

        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ DB更新中にエラーが発生しました: {e}"))
            return

        # ===============================================
        # 2. SecondaryCategory (副カテゴリ) の集計と更新を削除
        # ===============================================
        # 階層統合により、SecondaryCategoryの集計処理は不要になりました。


        self.stdout.write(self.style.NOTICE('--- カテゴリ商品数集計を終了しました ---'))