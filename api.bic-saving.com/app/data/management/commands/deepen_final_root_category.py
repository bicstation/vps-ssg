# /var/www/api.bic-saving.com/app/data/management/commands/deepen_final_root_category.py

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F
from data.models import PrimaryCategory, Product

class Command(BaseCommand):
    help = '残りの主要カテゴリを新しい親ノードの下に再配置し、ルートカテゴリの最終クリーンアップを行います。'

    def handle(self, *args, **options):
        self.stdout.write("--- 1. 最終ルートカテゴリの階層深化とクリーンアップを開始 ---")

        # 1. 新しい親カテゴリ「趣味・エンタメ・専門」を取得または作成
        new_parent_name = '趣味・エンタメ・専門'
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


        # 2. 移動対象となるカテゴリ名の定義 (残りの主要ルートノード)
        target_category_names = [
            '双眼鏡・望遠鏡', 'ゲーム・おもちゃ', 'ビジネス・産業', 
            '冠婚葬祭・宗教', 'スポーツ用品', '家庭医学・健康・福祉', 
            '本・雑誌,ホビー・エンターテイメント', '梱包用品',
        ]

        target_ids_to_move = []
        total_merged_products = 0
        total_merged_nodes = 0
        
        try:
            with transaction.atomic():
                
                # A. 重複ノードのチェックと統合
                for name in target_category_names:
                    candidates = PrimaryCategory.objects.filter(
                        parent_id__isnull=True, name=name
                    ).exclude(id=new_parent_id).order_by('-product_count')

                    if candidates.exists():
                        primary_candidate = candidates.first()
                        target_ids_to_move.append(primary_candidate.id)

                        if candidates.count() > 1:
                            redundant_candidates = candidates.exclude(id=primary_candidate.id)
                            for redundant_cat in redundant_candidates:
                                product_count = redundant_cat.product_count
                                if product_count > 0:
                                    Product.objects.filter(final_category_id=redundant_cat.id).update(
                                        final_category_id=primary_candidate.id
                                    )
                                    PrimaryCategory.objects.filter(id=primary_candidate.id).update(
                                        product_count=F('product_count') + product_count
                                    )
                                    total_merged_products += product_count
                                redundant_cat.delete()
                                total_merged_nodes += 1
                                self.stdout.write(f"   -> 統合: 重複ルートカテゴリ '{name}' のノードID {redundant_cat.id} を削除。")

                
                # B. 不自然なノードのクリーンアップ (修正ロジック)
                
                # 1. 不自然な文字を含むノードの削除 (商品数0を対象とし、child_countのチェックは行わない)
                # 子ノードを持つ場合、リレーションによって削除がブロックされるため、安全に削除できるはずです。
                deleted_count, _ = PrimaryCategory.objects.filter(
                    parent_id__isnull=True,
                    product_count=0,
                    name__contains='{@@#List' # 例: {@@#List(id=...
                ).delete()
                self.stdout.write(f"   -> クリーンアップ: 不自然な文字列ノード {deleted_count} 件を削除しました。")


                # 2. カンマ区切りのノードのリネームと移動対象への追加
                
                # '本・雑誌,ホビー・エンターテイメント' をリネーム
                renamed_count = PrimaryCategory.objects.filter(
                    parent_id__isnull=True,
                    name='本・雑誌,ホビー・エンターテイメント'
                ).update(name='ホビー・エンターテイメント')
                if renamed_count > 0:
                    self.stdout.write(f"   -> クリーンアップ: '本・雑誌,ホビー・エンターテイメント'を'ホビー・エンターテイメント'にリネームしました。")
                
                # リネームされたノードを移動対象に追加
                renamed_node = PrimaryCategory.objects.filter(name='ホビー・エンターテイメント').first()
                if renamed_node and renamed_node.id not in target_ids_to_move and renamed_node.parent_id is None:
                    target_ids_to_move.append(renamed_node.id)


                # C. 統合・リネーム後に残ったノードを新しい親IDの下に移動
                target_categories_to_move = PrimaryCategory.objects.filter(id__in=target_ids_to_move)
                target_categories_to_move = target_categories_to_move.filter(parent_id__isnull=True) # まだ移動していないノードのみ

                target_count = target_categories_to_move.count()
                self.stdout.write(f"\n🔍 移動対象となる子カテゴリ数 (最終統合後): {target_count:,} 件")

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

                # D. 新しい親カテゴリの product_count を最終更新
                PrimaryCategory.objects.filter(id=new_parent_id).update(
                    product_count=F('product_count') + total_moved_products
                )
                
                self.stdout.write(f"\n📈 親カテゴリ (ID: {new_parent_id}) に {total_moved_products:,} 件の商品を関連付けました。")
                self.stdout.write(self.style.SUCCESS(f"🔥 合計 {total_merged_nodes} 件の重複ノードを削除し、{total_merged_products:,} 件の商品を統合しました。"))


            self.stdout.write(self.style.SUCCESS("\n--- 処理完了 ---"))
            self.stdout.write(f"✅ カテゴリツリーの最終深化とクリーンアップが成功しました。")

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"重大なエラーが発生しました: {e}。トランザクションはロールバックされました。"))