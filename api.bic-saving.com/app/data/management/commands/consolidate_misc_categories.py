# /var/www/api.bic-saving.com/app/data/management/commands/consolidate_misc_categories.py

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F
from data.models import PrimaryCategory, Product

class Command(BaseCommand):
    help = '重複している「その他」カテゴリの商品をID:7639に統合し、元のノードを削除します。'

    def handle(self, *args, **options):
        self.stdout.write("--- 1. 「その他」カテゴリの統合を開始 ---")

        # 1. 統合先カテゴリIDの定義
        TARGET_CATEGORY_ID = 7639
        
        # 2. 統合対象ノードを特定
        # ターゲットは、ルートノードかつ商品があり、名前が「その他」または「その他」に類するもの
        # ただし、統合先である TARGET_CATEGORY_ID 自体は除外します。
        target_categories = PrimaryCategory.objects.filter(
            parent_id__isnull=True,    # ルートノード
            product_count__gt=0,       # 商品が紐づいている
            name__in=['その他', 'その他(大分類)', 'その他（未分類）'] # 統合対象のカテゴリ名
        ).exclude(
            id=TARGET_CATEGORY_ID
        ).values('id', 'name')

        target_ids = [item['id'] for item in target_categories]
        target_names = [item['name'] for item in target_categories]

        target_count = len(target_ids)
        self.stdout.write(f"🔍 統合対象となる重複「その他」カテゴリ数: {target_count:,} 件")
        self.stdout.write(f"   -> 対象カテゴリID: {target_ids}")
        
        if target_count == 0:
            self.stdout.write(self.style.WARNING("⚠️ 統合対象となる重複「その他」カテゴリは見つかりませんでした。"))
            return

        total_reassigned_products = 0

        try:
            with transaction.atomic():
                # 3. 商品の final_category_id を再割り当て
                for old_cat_id in target_ids:
                    # 対象カテゴリに紐づく商品数をカウント
                    product_count = Product.objects.filter(final_category_id=old_cat_id).count()

                    if product_count > 0:
                        # Productのfinal_category_idを統合先カテゴリIDに更新
                        Product.objects.filter(final_category_id=old_cat_id).update(
                            final_category_id=TARGET_CATEGORY_ID
                        )
                        total_reassigned_products += product_count
                        self.stdout.write(f"   -> カテゴリID {old_cat_id} ({PrimaryCategory.objects.get(id=old_cat_id).name}) から {product_count:,} 件の商品を再割り当てしました。")


                # 4. 統合先カテゴリの product_count を更新 (今回移動した件数を加算)
                PrimaryCategory.objects.filter(id=TARGET_CATEGORY_ID).update(
                    product_count=F('product_count') + total_reassigned_products
                )
                
                # 更新後の「その他」の商品数を取得
                target_category = PrimaryCategory.objects.get(id=TARGET_CATEGORY_ID)

                self.stdout.write(f"\n📈 統合先カテゴリ (ID: {TARGET_CATEGORY_ID}, Name: '{target_category.name}') の商品数を {total_reassigned_products:,} 件更新しました。")
                self.stdout.write(f"   -> 現在の総商品数: {target_category.product_count:,} 件")

                # 5. 元のノードを物理削除
                deleted_count, _ = PrimaryCategory.objects.filter(id__in=target_ids).delete()

                self.stdout.write(self.style.SUCCESS(f"🔥 データベースから {deleted_count:,} 件の重複「その他」カテゴリノードを物理削除しました。"))

            self.stdout.write(self.style.SUCCESS("\n--- 処理完了 ---"))
            self.stdout.write(f"✅ 合計 {total_reassigned_products:,} 件の商品が ID: 7639 に統合されました。")

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"重大なエラーが発生しました: {e}。トランザクションはロールバックされました。"))