# /var/www/api.bic-saving.com/app/data/management/commands/check_cleanup_status.py

from django.core.management.base import BaseCommand
from data.models import PrimaryCategory, Product
from django.db.models import Count

class Command(BaseCommand):
    help = '最終的なカテゴリツリーの整理状態を確認します。'

    def handle(self, *args, **options):
        self.stdout.write("--- 最終カテゴリツリー整理状態の確認 ---")

        # 1. ルート直下に残るべきではないノードのチェック (商品数0で子持ちのノード)
        # 'アクセサリー'や'コスメ・化粧品'などが含まれていないかチェック
        # (ただし、一時的に名前変更された子ノードは残っています)
        unwanted_root_nodes = PrimaryCategory.objects.filter(
            parent_id__isnull=True, 
            product_count=0
        ).exclude(
            # 既存の主要な5つの親カテゴリIDを除外 (ID 11894, 11897, 11895, 11896, 11898)
            id__in=[11894, 11897, 11895, 11896, 11898] 
        ).annotate(
            children_count=Count('children')
        ).filter(children_count__gt=0)
        
        self.stdout.write("\n--- ルート直下に残るべきではないノード (商品数0, 子持ち) ---")
        if unwanted_root_nodes.exists():
            for node in unwanted_root_nodes:
                self.stdout.write(self.style.WARNING(f"⚠️ 警告: ID {node.id} ('{node.name}') がルートに残っています。子数: {node.children_count}"))
        else:
            self.stdout.write(self.style.SUCCESS("✅ ルート直下の余分な子持ちノードはすべて移動または統合されました。"))


        # 2. 'その他'ノードのチェック (ID: 7639)
        other_node_exists = PrimaryCategory.objects.filter(id=7639).exists()
        self.stdout.write("\n--- 'その他' (ID: 7639) の存在チェック ---")
        if other_node_exists:
            self.stdout.write(self.style.WARNING("⚠️ 警告: 'その他' (ID: 7639) ノードが残っています。"))
        else:
            self.stdout.write(self.style.SUCCESS("✅ 'その他' ノードは正しく削除されました。"))


        # 3. 未分類商品 (final_category_id = 7639) のチェック
        products_in_other = Product.objects.filter(final_category_id=7639).count()
        self.stdout.write("\n--- 'その他' に紐づく商品チェック ---")
        if products_in_other > 0:
            self.stdout.write(self.style.WARNING(f"⚠️ 警告: 'その他' (ID: 7639) に紐づく商品が {products_in_other:,} 件残っています。"))
        else:
            self.stdout.write(self.style.SUCCESS("✅ 未分類商品は全て最大カテゴリ ('レジャー・アウトドア') へ移動されました。"))


        # 4. 主要カテゴリの商品数確認 (レジャー・アウトドア)
        try:
            leisure_node = PrimaryCategory.objects.get(id=11894)
            self.stdout.write("\n--- 'レジャー・アウトドア' (ID: 11894) の商品数確認 ---")
            self.stdout.write(self.style.NOTICE(f"現在のレジャー・アウトドアの商品数: {leisure_node.product_count:,} 件"))
        except PrimaryCategory.DoesNotExist:
            self.stdout.write(self.style.ERROR("重大エラー: 'レジャー・アウトドア' ノードが見つかりません。"))

        self.stdout.write("\n--- 確認完了 ---")