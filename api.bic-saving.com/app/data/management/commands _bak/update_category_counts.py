import os
from django.core.management.base import BaseCommand
from django.db.models import Count, F
from django.db import transaction

# SecondaryCategory を削除し、PrimaryCategory のみインポート
from data.models import PrimaryCategory 

class Command(BaseCommand):
    help = 'PrimaryCategoryの商品数を集計し、DBのproduct_countフィールドを更新します。'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('--- カテゴリ商品数集計を開始 ---'))

        # ===============================================
        # 1. PrimaryCategory (統合カテゴリ) の集計と更新
        # ===============================================
        self.stdout.write('▶ カテゴリの商品数を集計中...')
        
        # リレーション名 'productcategory' を使用して集計
        primary_counts = PrimaryCategory.objects.annotate(
            count=Count('productcategory', distinct=True)
        ).values('id', 'count')

        updated_count = 0
        
        # バルクアップデートの効率化
        updates = []
        for item in primary_counts:
            # 更新が必要なレコードのIDとカウントを保持
            updates.append(
                PrimaryCategory(id=item['id'], product_count=item['count'])
            )

        with transaction.atomic():
            # bulk_update を使用して一度に更新
            PrimaryCategory.objects.bulk_update(updates, ['product_count'])
            updated_count = len(updates)
            
        self.stdout.write(self.style.SUCCESS(f'✅ PrimaryCategory: {updated_count:,} 件のレコードを更新しました。'))


        # ===============================================
        # 2. SecondaryCategory (副カテゴリ) の集計と更新を削除
        # ===============================================
        # 階層統合により、SecondaryCategoryの集計処理は不要になりました。


        self.stdout.write(self.style.NOTICE('--- カテゴリ商品数集計を終了しました ---'))