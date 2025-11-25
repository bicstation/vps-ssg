# /var/www/api.bic-saving.com/app/data/management/commands/update_category_counts.py

# ==============================================================================
# 📄 スクリプト説明: PrimaryCategoryの商品数 (product_count) の更新
# ==============================================================================
# 目的: 
#   Productテーブルの 'final_category_id' (接続に成功した単一外部キー) を集計し、
#   PrimaryCategoryテーブルの 'product_count' フィールドを一括で更新する。
# 
# 前提:
#   1. Productモデルに 'final_category' が存在し、データが正しく接続済みであること。
# ==============================================================================

import os
from django.core.management.base import BaseCommand
from django.db.models import Count, F
from django.db import transaction

# 💡 モデルのインポート: PrimaryCategory と Product が必要です
from data.models import PrimaryCategory, Product 

# --- 定数 ---
CHUNK_SIZE = 1000

class Command(BaseCommand):
    help = 'Productの final_category_id に基づいて PrimaryCategoryの商品数 (product_count) を更新する'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("--- 1. PrimaryCategory 商品数集計を開始 ---"))
        
        # 1. Productの final_category_id ごとに件数を集計する
        self.stdout.write("🔍 final_category_id に基づき、Product件数を集計中...")
        
        # ★★★ ここが重要: Productテーブルから final_category_id で集計 ★★★
        category_counts = Product.objects.filter(
            final_category_id__isnull=False
        ).values(
            'final_category_id'
        ).annotate(
            count=Count('final_category_id')
        )
        
        self.stdout.write(f"✅ 集計されたカテゴリ種類: {len(category_counts):,} 件")

        # 2. 全ての PrimaryCategory の product_count を 0 にリセット
        self.stdout.write("⚙️ 全ての PrimaryCategory.product_count を 0 にリセット中...")
        try:
            with transaction.atomic():
                 # 集計対象外のカテゴリの商品数も0にするために、リセットを先に行う
                 PrimaryCategory.objects.all().update(product_count=0)
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ product_count リセット中にエラー: {e}"))
            return
            
        # 3. 集計結果を反映するリストを作成
        updates = []
        for item in category_counts:
            category_id = item['final_category_id']
            product_count = item['count']
            
            # 更新するPrimaryCategoryインスタンスを作成
            updates.append(
                PrimaryCategory(
                    id=category_id,
                    product_count=product_count
                )
            )

        self.stdout.write(f"💾 PrimaryCategory {len(updates):,} 件の更新準備完了...")
        
        # 4. 一括更新を実行
        updated_count = 0
        
        try:
            with transaction.atomic():
                # bulk_update を使用して一度に更新
                PrimaryCategory.objects.bulk_update(
                    updates, 
                    ['product_count'], 
                    batch_size=CHUNK_SIZE
                )
                updated_count = len(updates)
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ PrimaryCategory の一括更新中にエラーが発生しました: {e}"))
            return
            
        self.stdout.write(self.style.NOTICE("--- 3. 処理完了 ---"))
        self.stdout.write(self.style.SUCCESS(
            f'✅ PrimaryCategory: {updated_count:,} 件のレコードを更新しました。'
        ))