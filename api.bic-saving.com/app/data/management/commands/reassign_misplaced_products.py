# /var/www/api.bic-saving.com/app/data/management/commands/reassign_misplaced_products.py

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F
from data.models import PrimaryCategory, Product

class Command(BaseCommand):
    help = 'ノード名にカテゴリパス文字列を含むカテゴリの商品を汎用カテゴリに再割り当てし、元のカテゴリを削除します。'

    def get_or_create_misc_category(self):
        """汎用「その他」カテゴリを取得または作成します。"""
        # ID: 7639 の「その他」カテゴリが存在するなら、それを使用
        MISC_CATEGORY_ID = 7639
        misc_category = PrimaryCategory.objects.filter(id=MISC_CATEGORY_ID).first()
        
        if misc_category and misc_category.name == 'その他':
            self.stdout.write(f"✅ 既存の汎用カテゴリを使用: ID={misc_category.id}, Name='{misc_category.name}'")
            return misc_category
        
        # ID: 7639 がない、または名前が違う場合は、新しい汎用カテゴリを作成
        misc_category, created = PrimaryCategory.objects.get_or_create(
            name='汎用その他カテゴリ', 
            defaults={'parent_id': None, 'product_count': 0, 'status': 1}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f"✅ 新しい汎用カテゴリを作成: ID={misc_category.id}, Name='{misc_category.name}'"))
        else:
             self.stdout.write(f"✅ 既存の汎用カテゴリを使用: ID={misc_category.id}, Name='{misc_category.name}'")

        return misc_category

    def handle(self, *args, **options):
        self.stdout.write("--- 1. 不自然なカテゴリパス文字列ノードのクリーンアップを開始 ---")

        # 1. 汎用カテゴリを取得または作成
        misc_category = self.get_or_create_misc_category()
        target_category_id = misc_category.id
        
        # 2. 削除対象ノードを特定
        # ターゲットは、ルートノードで、かつ名前に階層区切り文字を含むもの
        # (リストアップ結果から 'Firsthand'のようなブランド名は除外する)
        target_categories = PrimaryCategory.objects.filter(
            parent_id__isnull=True,  # ルートノード
            name__regex=r'(>|＞)',  # 名前に '>' または '＞' を含む
            product_count__gt=0      # 商品が紐づいている
        ).values_list('id', flat=True)

        target_count = target_categories.count()
        self.stdout.write(f"🔍 再割り当て対象カテゴリ数: {target_count:,} 件")

        if target_count == 0:
            self.stdout.write(self.style.WARNING("⚠️ 再割り当て対象となるカテゴリノードは見つかりませんでした。"))
            return

        total_reassigned_products = 0

        try:
            with transaction.atomic():
                # 3. 商品の final_category_id を再割り当て
                for old_cat_id in target_categories:
                    # 対象カテゴリに紐づく商品数をカウント
                    product_count = Product.objects.filter(final_category_id=old_cat_id).count()

                    if product_count > 0:
                        # Productのfinal_category_idを汎用カテゴリIDに更新
                        Product.objects.filter(final_category_id=old_cat_id).update(
                            final_category_id=target_category_id
                        )
                        total_reassigned_products += product_count
                        self.stdout.write(f"   -> カテゴリID {old_cat_id} から {product_count:,} 件の商品を再割り当てしました。")

                # 4. 汎用カテゴリの product_count を更新 (正確な件数を再集計)
                # 今回は更新したので、直接加算
                PrimaryCategory.objects.filter(id=target_category_id).update(
                    product_count=F('product_count') + total_reassigned_products
                )
                self.stdout.write(f"\n📈 汎用カテゴリ (ID: {target_category_id}) に {total_reassigned_products:,} 件の商品を追加しました。")

                # 5. 元のノードを物理削除
                deleted_count, _ = PrimaryCategory.objects.filter(id__in=list(target_categories)).delete()

                self.stdout.write(self.style.SUCCESS(f"🔥 データベースから {deleted_count:,} 件の不自然なカテゴリノードを物理削除しました。"))

            self.stdout.write(self.style.SUCCESS("\n--- 処理完了 ---"))
            self.stdout.write(f"✅ 合計 {total_reassigned_products:,} 件の商品が再割り当てされました。")

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"重大なエラーが発生しました: {e}。トランザクションはロールバックされました。"))