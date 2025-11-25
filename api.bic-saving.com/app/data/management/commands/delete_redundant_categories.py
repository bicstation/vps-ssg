# /var/www/api.bic-saving.com/app/data/management/commands/delete_redundant_categories.py

# ==============================================================================
# 📄 スクリプト説明: PrimaryCategoryの冗長ノード物理削除
# ==============================================================================
# 目的: 
#   商品数がゼロ (product_count = 0) であり、かつ、子カテゴリを持たない
#   冗長なカテゴリノードをデータベースから物理的に削除する。
# 
# 前提:
#   - cleanup_empty_categories.py と同じロジックで削除対象を特定する。
#   - 削除対象ノードには、他のテーブルから外部キー参照がないことを確認済みとする。
#     (Product.final_category_id は product_count=0 のノードを参照しないため安全)
# ==============================================================================

from django.core.management.base import BaseCommand
from django.db.models import Count
from django.db import transaction

# 💡 モデルのインポート
from data.models import PrimaryCategory 

class Command(BaseCommand):
    help = '商品数ゼロで、子を持たない冗長なPrimaryCategoryノードを物理削除します。'

    def handle(self, *args, **options):
        self.stdout.write("--- 1. PrimaryCategory 冗長ノード物理削除を開始 ---")
        
        # 1. 削除対象のノードを特定 (cleanup_empty_categories.py と同じロジック)
        self.stdout.write("🔍 削除対象となる冗長ノードを特定中...")

        # product_count = 0 のカテゴリに子カテゴリ数 (num_children) を注釈付け
        target_categories = PrimaryCategory.objects.filter(
            product_count=0
        ).annotate(
            num_children=Count('children') 
        )

        # 2. フィルタリング: 子カテゴリがゼロ (num_children=0) のノードのみを削除対象とする
        categories_to_delete = target_categories.filter(
            num_children=0
        )
        
        total_to_delete = categories_to_delete.count()
        self.stdout.write(f"✅ 削除対象として特定された冗長ノード数: {total_to_delete:,} 件")

        if total_to_delete == 0:
            self.stdout.write(self.style.SUCCESS("🎉 削除対象の冗長ノードはありませんでした。"))
            return

        # 3. 物理削除を実行
        self.stdout.write(self.style.WARNING(f"🔥 データベースから {total_to_delete:,} 件のノードを物理削除します。"))

        try:
            with transaction.atomic():
                # 削除を実行し、削除されたオブジェクトの数と内訳を返す
                deleted_info = categories_to_delete.delete()
                deleted_count = deleted_info[0] # 削除されたオブジェクトの総数
                
            self.stdout.write("--- 4. 処理完了 ---")
            self.stdout.write(self.style.SUCCESS(
                f"✅ PrimaryCategory から {deleted_count:,} 件の冗長ノードを正常に削除しました。"
            ))
            
            # 💡 削除されたオブジェクトの内訳（PrimaryCategoryのみ）
            deleted_primary_count = deleted_info[1].get('data.PrimaryCategory', 0)
            if deleted_count != deleted_primary_count:
                 self.stdout.write(self.style.WARNING(
                    f"⚠️ 削除されたオブジェクトの内訳にPrimaryCategory以外のモデルが含まれる可能性があります。"
                 ))
                 
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ DB削除中にエラーが発生しました: {e}"))
            
        self.stdout.write(self.style.NOTICE(
            "\n💡 次のステップ: 削除後、ツリーの最終確認に進みます。"
        ))