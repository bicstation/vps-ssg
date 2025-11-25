# /var/www/api.bic-saving.com/app/data/management/commands/reassign_brand_and_misc_products.py

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F
from data.models import PrimaryCategory, Product

class Command(BaseCommand):
    help = 'ルートに残っているブランド名や文字化けノードの商品を汎用カテゴリに再割り当てし、元のカテゴリを削除します。'

    def handle(self, *args, **options):
        self.stdout.write("--- 1. ブランド・文字化けノードの最終クリーンアップを開始 ---")

        # 1. 汎用カテゴリIDと、除外する（残す）主要カテゴリ名を定義
        MISC_CATEGORY_ID = 7639  # 既存の「その他」カテゴリ
        misc_category = PrimaryCategory.objects.get(id=MISC_CATEGORY_ID)
        
        # ツリーの核として残すべき主要カテゴリ（リストアップ結果から判断）
        CORE_CATEGORIES_TO_EXCLUDE = [
            'ファッション', 'ファッション・アクセサリー', '旅行用かばん・バッグ', 'ベビー用品',
            '本・雑誌', 'CD', '家具', 'ゲーム・おもちゃ', 'フード', '旅行用品', 
            'ビジネス・産業', '冠婚葬祭・宗教', '食品・飲料', 'DVD・ビデオ', 'ホーム・ガーデン', 
            'スポーツ用品', '本・雑誌,ホビー・エンターテイメント', 'その他' # 汎用カテゴリ自体も除外
        ]

        # 2. 削除対象ノードを特定
        # ターゲットは、ルートノードかつ商品があり、主要カテゴリではないもの
        target_categories = PrimaryCategory.objects.filter(
            parent_id__isnull=True,    # ルートノード
            product_count__gt=0,       # 商品が紐づいている
        ).exclude(
            name__in=CORE_CATEGORIES_TO_EXCLUDE # 主要カテゴリを除外
        ).values('id', 'name')

        target_ids = [item['id'] for item in target_categories]
        target_names = [item['name'] for item in target_categories]

        target_count = len(target_ids)
        self.stdout.write(f"🔍 再割り当て対象カテゴリ数: {target_count:,} 件")
        self.stdout.write(f"   -> 対象カテゴリ (一部): {target_names[:5]}...")

        if target_count == 0:
            self.stdout.write(self.style.WARNING("⚠️ 再割り当て対象となるカテゴリノードは見つかりませんでした。"))
            return

        total_reassigned_products = 0

        try:
            with transaction.atomic():
                # 3. 商品の final_category_id を再割り当て
                for old_cat_id in target_ids:
                    # 対象カテゴリに紐づく商品数をカウント
                    product_count = Product.objects.filter(final_category_id=old_cat_id).count()

                    if product_count > 0:
                        # Productのfinal_category_idを汎用カテゴリIDに更新
                        Product.objects.filter(final_category_id=old_cat_id).update(
                            final_category_id=MISC_CATEGORY_ID
                        )
                        total_reassigned_products += product_count
                        # self.stdout.write(f"   -> カテゴリID {old_cat_id} から {product_count:,} 件の商品を再割り当てしました。")


                # 4. 汎用カテゴリの product_count を更新 (今回移動した件数を加算)
                PrimaryCategory.objects.filter(id=MISC_CATEGORY_ID).update(
                    product_count=F('product_count') + total_reassigned_products
                )
                
                # 更新後の「その他」の商品数を取得
                misc_category.refresh_from_db()

                self.stdout.write(f"\n📈 汎用カテゴリ (ID: {MISC_CATEGORY_ID}, Name: '{misc_category.name}') の商品数を {total_reassigned_products:,} 件更新しました。")
                self.stdout.write(f"   -> 現在の総商品数: {misc_category.product_count:,} 件")

                # 5. 元のノードを物理削除
                deleted_count, _ = PrimaryCategory.objects.filter(id__in=target_ids).delete()

                self.stdout.write(self.style.SUCCESS(f"🔥 データベースから {deleted_count:,} 件のブランド/文字化けカテゴリノードを物理削除しました。"))

            self.stdout.write(self.style.SUCCESS("\n--- 処理完了 ---"))
            self.stdout.write(f"✅ 合計 {total_reassigned_products:,} 件の商品が再割り当てされ、ツリーのトップレベルがクリーンになりました。")

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"重大なエラーが発生しました: {e}。トランザクションはロールバックされました。"))