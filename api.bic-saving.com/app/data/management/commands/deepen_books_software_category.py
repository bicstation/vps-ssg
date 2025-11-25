# /var/www/api.bic-saving.com/app/data/management/commands/deepen_books_software_category.py

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F
from data.models import PrimaryCategory, Product

class Command(BaseCommand):
    help = '本・雑誌、PCソフト関連のカテゴリを新しい親ノードの下に再配置し、階層を深化させます。重複ルートカテゴリの統合も同時に行います。'

    def handle(self, *args, **options):
        self.stdout.write("--- 1. 本・雑誌/PCソフトカテゴリの階層深化を開始 ---")

        # 1. 新しい親カテゴリ「本・雑誌・PCソフト」を取得または作成
        new_parent_name = '本・雑誌・PCソフト'
        try:
            new_parent_category, created = PrimaryCategory.objects.get_or_create(
                name=new_parent_name, 
                defaults={'parent_id': None, 'product_count': 0}
            )
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"親カテゴリ作成エラー: {e}"))
            return

        new_parent_id = new_parent_category.id
        if created:
            self.stdout.write(self.style.SUCCESS(f"✅ 新しい親カテゴリを作成: ID={new_parent_category.id}, Name='{new_parent_name}'"))
        else:
            self.stdout.write(f"✅ 既存の親カテゴリを使用: ID={new_parent_category.id}, Name='{new_parent_name}'")


        # 2. 移動対象となるカテゴリ名の定義 (ルートノードリストから選定)
        target_category_names = [
            '本・雑誌', '書籍', 'PCソフト', '医学', 'プログラミング', '経営学', 
            '工学', '料理', '自己啓発', 'アプリケーション', 
            # 既に親を持つノードは自動的に除外される
        ]

        target_ids_to_move = []
        total_merged_products = 0
        total_merged_nodes = 0
        
        try:
            with transaction.atomic():
                
                # 3. 重複ノードのチェックと統合
                for name in target_category_names:
                    # ルートノードで、かつ現在の親カテゴリではない候補を検索
                    candidates = PrimaryCategory.objects.filter(
                        parent_id__isnull=True,
                        name=name
                    ).exclude(id=new_parent_id).order_by('-product_count')

                    if candidates.exists():
                        primary_candidate = candidates.first()
                        target_ids_to_move.append(primary_candidate.id)

                        # 重複ノードがある場合、統合処理を実行
                        if candidates.count() > 1:
                            redundant_candidates = candidates.exclude(id=primary_candidate.id)
                            
                            for redundant_cat in redundant_candidates:
                                product_count = redundant_cat.product_count
                                if product_count > 0:
                                    # 商品を「正」のノードに更新
                                    Product.objects.filter(final_category_id=redundant_cat.id).update(
                                        final_category_id=primary_candidate.id
                                    )
                                    # 「正」のノードの product_count を更新
                                    PrimaryCategory.objects.filter(id=primary_candidate.id).update(
                                        product_count=F('product_count') + product_count
                                    )
                                    total_merged_products += product_count

                                # 冗長ノードを物理削除
                                redundant_cat.delete()
                                total_merged_nodes += 1
                                self.stdout.write(f"   -> WARNING: 重複ルートカテゴリ '{name}' (ID: {redundant_cat.id}) の商品 {product_count:,} 件をID: {primary_candidate.id} に統合し、ノードを削除しました。")

                
                # 4. 統合後に残ったノードを新しい親IDの下に移動
                # 既に親を持つノードは filter(parent_id__isnull=True) で除外される
                target_categories_to_move = PrimaryCategory.objects.filter(id__in=target_ids_to_move)
                
                # 念のため、親IDがNULLのノードのみを対象にする
                target_categories_to_move = target_categories_to_move.filter(parent_id__isnull=True)
                
                target_count = target_categories_to_move.count()
                
                self.stdout.write(f"\n🔍 移動対象となる子カテゴリ数 (統合後): {target_count:,} 件")

                if target_count == 0:
                    self.stdout.write(self.style.WARNING("⚠️ 移動対象となるカテゴリノードは見つかりませんでした。"))
                    return

                total_moved_products = 0
                
                for category in target_categories_to_move:
                    # parent_idを更新
                    PrimaryCategory.objects.filter(id=category.id).update(
                        parent_id=new_parent_id
                    )
                    
                    total_moved_products += category.product_count
                    self.stdout.write(f"   -> カテゴリID {category.id} ('{category.name}') を親ID {new_parent_id} の下に移動しました。")

                # 5. 新しい親カテゴリの product_count を最終更新
                PrimaryCategory.objects.filter(id=new_parent_id).update(
                    product_count=F('product_count') + total_moved_products
                )
                
                self.stdout.write(f"\n📈 親カテゴリ (ID: {new_parent_id}) に {total_moved_products:,} 件の商品を関連付けました。")
                self.stdout.write(self.style.SUCCESS(f"🔥 合計 {total_merged_nodes} 件の重複ノードを削除し、{total_merged_products:,} 件の商品を統合しました。"))


            self.stdout.write(self.style.SUCCESS("\n--- 処理完了 ---"))
            self.stdout.write(f"✅ カテゴリツリーの階層深化と重複統合が成功しました。")

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"重大なエラーが発生しました: {e}。トランザクションはロールバックされました。"))