# /var/www/api.bic-saving.com/app/data/management/commands/deepen_final_cleanup.py

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F
from data.models import PrimaryCategory, Product

class Command(BaseCommand):
    help = '商品数1件または商品数0の子持ちルートノードを適切な親カテゴリの子として移動し、移動時の重複ノードを統合します。'

    def handle(self, *args, **options):
        self.stdout.write("--- 1. 最終クリーンアップ処理を開始 ---")

        # 既存の親カテゴリIDを取得
        try:
            parent_ids = {
                'レジャー・アウトドア': PrimaryCategory.objects.get(name='レジャー・アウトドア').id,
                'ファッション・生活用品': PrimaryCategory.objects.get(name='ファッション・生活用品').id,
                '趣味・エンタメ・専門': PrimaryCategory.objects.get(name='趣味・エンタメ・専門').id,
                'オフィス・ホーム・事務用品': PrimaryCategory.objects.get(name='オフィス・ホーム・事務用品').id,
                '本・雑誌・PCソフト': PrimaryCategory.objects.get(name='本・雑誌・PCソフト').id,
            }
        except PrimaryCategory.DoesNotExist as e:
            self.stdout.write(self.style.ERROR(f"必須の親カテゴリが見つかりません: {e}。処理を中止します。"))
            return
        
        # 移動対象ノードの定義と、紐づける親カテゴリのID
        # (前回の move_map をそのまま使用)
        move_map = {
            'OS': parent_ids['本・雑誌・PCソフト'], 'ネットワーク': parent_ids['本・雑誌・PCソフト'], 'マリンスポーツ': parent_ids['レジャー・アウトドア'], 
            '英語': parent_ids['本・雑誌・PCソフト'], '金融学': parent_ids['趣味・エンタメ・専門'], '出産・妊娠・子育て': parent_ids['ファッション・生活用品'],
            '哲学': parent_ids['趣味・エンタメ・専門'], '日本語・国語辞典': parent_ids['本・雑誌・PCソフト'], '薬学': parent_ids['趣味・エンタメ・専門'],
            'AV機器': parent_ids['趣味・エンタメ・専門'], 'Apparel & Accessories': parent_ids['ファッション・生活用品'],
            'CD,アニメ・ゲーム': parent_ids['趣味・エンタメ・専門'], 'CD,クラシック': parent_ids['趣味・エンタメ・専門'], 
            'CD,サウンドトラック': parent_ids['趣味・エンタメ・専門'], 'CD,ジャズ・フュージョン': parent_ids['趣味・エンタメ・専門'], 
            'CD,ヒーリング・ニューエイジ': parent_ids['趣味・エンタメ・専門'], 'CD,ワールドミュージック': parent_ids['趣味・エンタメ・専門'],
            'CD,邦楽': parent_ids['趣味・エンタメ・専門'], 'CD,洋楽': parent_ids['趣味・エンタメ・専門'], 'DIY用品': parent_ids['オフィス・ホーム・事務用品'], 
            'DVD・ビデオ,DVD': parent_ids['趣味・エンタメ・専門'], 'Health & Beauty': parent_ids['ファッション・生活用品'],
            'Home & Garden': parent_ids['オフィス・ホーム・事務用品'], 'Luggage & Bags': parent_ids['ファッション・生活用品'], 
            'おもちゃ・ゲーム': parent_ids['趣味・エンタメ・専門'], 'おもちゃ・趣味': parent_ids['趣味・エンタメ・専門'],
            'アクセサリー': parent_ids['ファッション・生活用品'], 
            'アクセサリー・ジュエリー': parent_ids['ファッション・生活用品'],
            'アパレル・アクセサリー': parent_ids['ファッション・生活用品'],
            'インテリア・エクステリア': parent_ids['オフィス・ホーム・事務用品'], 'インテリア・家具': parent_ids['オフィス・ホーム・事務用品'],
            'インテリア・寝具': parent_ids['オフィス・ホーム・事務用品'],
        }

        total_moved_nodes = 0
        total_integrated_nodes = 0
        total_moved_products = 0

        try:
            with transaction.atomic():
                
                # 処理を再実行するため、トランザクションロールバック前の途中まで移動したノードはそのままにしておく
                
                for name, new_parent_id in move_map.items():
                    # ルートノードにあるカテゴリを取得（まだ移動していないノードのみを対象とすることが望ましいが、ここではそのまま）
                    categories_to_move = PrimaryCategory.objects.filter(
                        parent_id__isnull=True, 
                        name=name
                    ).order_by('-product_count')

                    if not categories_to_move.exists():
                        continue

                    # 移動/統合先となるカテゴリを特定
                    # 既に目的の親ノードに同名カテゴリが存在するかチェック
                    existing_child = PrimaryCategory.objects.filter(
                        parent_id=new_parent_id,
                        name=name
                    ).first()

                    # 処理対象のノードをループ
                    for category in categories_to_move:
                        target_id = category.id

                        if existing_child:
                            # 統合処理：既に親ノードの下に同名カテゴリが存在する場合
                            
                            # 1. 商品を既存の子カテゴリに移動
                            if category.product_count > 0:
                                Product.objects.filter(final_category_id=target_id).update(
                                    final_category_id=existing_child.id
                                )
                                # 2. 親カテゴリ/既存の子カテゴリのproduct_countを更新
                                PrimaryCategory.objects.filter(id=existing_child.id).update(
                                    product_count=F('product_count') + category.product_count
                                )
                                total_moved_products += category.product_count

                            # 3. ノードを削除
                            if not category.children.exists():
                                category.delete()
                                total_integrated_nodes += 1
                                self.stdout.write(f"   -> 統合＆削除: ID {target_id} ('{name}') の商品を既存ノードID {existing_child.id} に統合し、削除しました。")
                            else:
                                self.stdout.write(f"   -> スキップ: ID {target_id} ('{name}') は子ノードを持つため削除をスキップしました (親IDはNULLのまま)。")

                        else:
                            # 移動処理：親ノードの下に同名カテゴリが存在しない場合
                            PrimaryCategory.objects.filter(id=target_id).update(
                                parent_id=new_parent_id
                            )
                            total_moved_nodes += 1
                            if category.product_count > 0:
                                total_moved_products += category.product_count
                                # 親カテゴリの product_count を更新
                                PrimaryCategory.objects.filter(id=new_parent_id).update(
                                    product_count=F('product_count') + category.product_count
                                )
                            self.stdout.write(f"   -> 移動: ID {target_id} ('{name}') を親ID {new_parent_id} の下に移動しました。")

                            # 移動後、このノードが新しい「既存の子」となる
                            existing_child = PrimaryCategory.objects.get(id=target_id)
                
                
                # 2. 商品数0で子ノードも持たないノードの一括削除 (最終クリーンアップ)
                
                # **修正点: get() の代わりに filter().order_by('-product_count').first() を使用**
                other_node = PrimaryCategory.objects.filter(name='その他').order_by('-product_count').first()
                if other_node is None:
                    self.stdout.write(self.style.ERROR("カテゴリ 'その他' が見つかりません。最終クリーンアップをスキップします。"))
                    other_id = 0 # 安全のため無効なIDを設定
                else:
                    other_id = other_node.id
                
                # ルートにあり、商品数0で、主要な親カテゴリと 'その他' ノードを除くノードを対象とする
                delete_candidates = PrimaryCategory.objects.filter(
                    parent_id__isnull=True,
                    product_count=0
                ).exclude(id__in=[v for v in parent_ids.values()] + [other_id]) 

                deleted_count = 0
                for cat in delete_candidates.iterator():
                    # 子カテゴリが存在しないことを確認してから削除
                    if not cat.children.exists():
                        cat.delete()
                        deleted_count += 1

                self.stdout.write(f"\n🧹 クリーンアップ: ルートに残った商品数0の子なしノード {deleted_count} 件を削除しました。")


            self.stdout.write("\n--- 処理結果 ---")
            self.stdout.write(self.style.SUCCESS(f"✅ 階層深化のため移動したノード総数: {total_moved_nodes} 件"))
            self.stdout.write(self.style.SUCCESS(f"✅ 統合し削除された重複ルートノード総数: {total_integrated_nodes} 件"))
            self.stdout.write(f"📈 移動/統合に伴い親カテゴリに加算された商品総数: {total_moved_products:,} 件")
            self.stdout.write(self.style.SUCCESS("\n--- 処理完了 ---"))
            self.stdout.write(f"✅ ツリーの階層深化と最終クリーンアップが成功しました。")

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"重大なエラーが発生しました: {e}。トランザクションはロールバックされました。"))