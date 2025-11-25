# /var/www/api.bic-saving.com/app/data/management/commands/list_root_categories.py

# ==============================================================================
# 📄 スクリプト説明: PrimaryCategory ルートノードのリストアップと集計
# ==============================================================================
# 目的: 
#   parent_idがNULLのノード（ツリーのルート）を取得し、そのノード自体に
#   紐づく商品数(product_count)と、直下に存在する子カテゴリの数(num_children)をレポートする。
#   これにより、ツリーのトップレベルの健全性を確認する。
# ==============================================================================

from django.core.management.base import BaseCommand
from django.db.models import Count, F
from data.models import PrimaryCategory 

class Command(BaseCommand):
    help = 'PrimaryCategoryのルートノードをリストアップし、商品数と子カテゴリ数を集計します。'

    def handle(self, *args, **options):
        self.stdout.write("--- 1. ルートカテゴリのリストアップと集計を開始 ---")
        
        # 1. ルートノードを取得し、子カテゴリ数（num_children）を注釈付け
        # children は PrimaryCategory の parent フィールドの related_name
        root_categories = PrimaryCategory.objects.filter(
            parent_id__isnull=True
        ).annotate(
            num_children=Count('children')
        ).order_by(F('product_count').desc(nulls_last=True), 'name') 
        # product_countが多い順にソート（NULLは最後に）、その後名前順

        total_roots = root_categories.count()
        self.stdout.write(f"✅ 検出されたルートノード（parent_id=NULL）の総数: {total_roots:,} 件")

        if total_roots == 0:
            self.stdout.write(self.style.WARNING("⚠️ ルートノードが見つかりませんでした。ツリー構造に問題がある可能性があります。"))
            return

        # 2. レポート出力
        self.stdout.write(self.style.NOTICE("\n--- 2. ルートカテゴリ詳細レポート (トップ50件) ---"))
        self.stdout.write("-" * 90)
        
        # レポートのヘッダー
        self.stdout.write(f"{'ID':<10}{'Product Count':<15}{'Child Count':<15}{'Category Name':<50}")
        self.stdout.write(f"{'-'*10:<10}{'-'*15:<15}{'-'*15:<15}{'-'*50:<50}")
        
        # データを取得して出力
        count = 0
        for cat in root_categories[:50]:
            self.stdout.write(
                f"{cat.id:<10}{cat.product_count:<15,}{cat.num_children:<15,}{cat.name:<50}"
            )
            count += 1
            if count >= 50 and total_roots > 50:
                self.stdout.write("... 検出されたルートノードが多いため、上位 50 件のみを表示しています ...")
                break

        self.stdout.write(f"\n--- 3. 処理完了 ---")
        self.stdout.write(self.style.SUCCESS("カテゴリツリーのトップレベルの確認が完了しました。"))
        
        self.stdout.write(self.style.NOTICE(
            "\n💡 次のステップ: レポートの内容に基づき、ツリー構造が期待通りであるかを確認します。"
        ))