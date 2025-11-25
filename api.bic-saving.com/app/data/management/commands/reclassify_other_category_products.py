# /var/www/api.bic-saving.com/app/data/management/commands/reclassify_other_category_products.py

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F
from data.models import PrimaryCategory, Product

# 既存の親カテゴリ情報を辞書で取得 (確実なIDを使用するため)
def get_parent_categories():
    mapping = {}
    try:
        mapping = {
            'レジャー・アウトドア': PrimaryCategory.objects.get(name='レジャー・アウトドア').id,
            'ファッション・生活用品': PrimaryCategory.objects.get(name='ファッション・生活用品').id,
            '趣味・エンタメ・専門': PrimaryCategory.objects.get(name='趣味・エンタメ・専門').id,
            'オフィス・ホーム・事務用品': PrimaryCategory.objects.get(name='オフィス・ホーム・事務用品').id,
            '本・雑誌・PCソフト': PrimaryCategory.objects.get(name='本・雑誌・PCソフト').id,
        }
    except PrimaryCategory.DoesNotExist as e:
        raise Exception(f"必須の親カテゴリが見つかりません: {e}")
    return mapping

# キーワードマッピングの定義
def get_keyword_map(parent_ids):
    return {
        # レジャー・アウトドア
        parent_ids['レジャー・アウトドア']: ['キャンプ', 'テント', 'バーベキュー', 'BBQ', '登山', 'アウトドア', '釣り', 'マリンスポーツ'],
        
        # ファッション・生活用品
        parent_ids['ファッション・生活用品']: ['服', 'ウェア', 'バッグ', '靴', 'アクセサリー', 'ジュエリー', 'ボトル', '水筒', 'アパレル', 'ファッション', 'ベビー', 'フード', '飲料'],
        
        # 趣味・エンタメ・専門
        parent_ids['趣味・エンタメ・専門']: ['ゲーム', 'おもちゃ', 'DVD', 'CD', 'ホビー', 'カメラ', '望遠鏡', '双眼鏡', 'スポーツ', 'フィギュア', '模型', 'ビジネス', '産業', '専門書'],
        
        # オフィス・ホーム・事務用品
        parent_ids['オフィス・ホーム・事務用品']: ['チェア', 'デスク', 'ファイル', '文具', '事務', '家庭', 'ホーム', '家具', 'DIY', 'ガーデン', 'ラミネート', 'ラベル', '梱包'],
        
        # 本・雑誌・PCソフト
        parent_ids['本・雑誌・PCソフト']: ['本', '書籍', '雑誌', 'PCソフト', 'OS', 'プログラミング', '医学', '工学', '経営学', 'ソフトウェア', 'ネットワーキング'],
    }


class Command(BaseCommand):
    help = 'ID=7639（その他）に紐づく商品を、商品名と説明に基づいて既存の親カテゴリに再分類します。'

    def handle(self, *args, **options):
        self.stdout.write("--- 1. 'その他'カテゴリの商品再分類を開始 ---")
        
        # 1. 'その他'カテゴリの特定と重複ノードのクリーンアップ
        try:
            # 商品数が最大である'その他'ノードを取得
            other_candidates = PrimaryCategory.objects.filter(name='その他').order_by('-product_count')
            
            if not other_candidates.exists():
                 self.stdout.write(self.style.ERROR("カテゴリ 'その他' が見つかりません。処理を中止します。"))
                 return

            OTHER_CATEGORY = other_candidates.first()
            OTHER_CATEGORY_ID = OTHER_CATEGORY.id
            
            # 商品数0の重複ノードを削除 (クリーンアップ)
            redundant_others = other_candidates.filter(product_count=0).exclude(id=OTHER_CATEGORY_ID)
            deleted_count, _ = redundant_others.delete()
            if deleted_count > 0:
                self.stdout.write(f"🧹 クリーンアップ: 商品数0の重複 'その他' ノード {deleted_count} 件を削除しました。")
            
        except Exception as e:
             self.stdout.write(self.style.ERROR(f"カテゴリ 'その他' の特定中にエラー: {e}"))
             return
        
        try:
            parent_ids = get_parent_categories()
        except Exception as e:
            self.stdout.write(self.style.ERROR(str(e)))
            return

        KEYWORD_MAP = get_keyword_map(parent_ids)
        TOTAL_PRODUCTS_COUNT = Product.objects.filter(final_category_id=OTHER_CATEGORY_ID).count()
        
        self.stdout.write(f"🔍 'その他' (ID: {OTHER_CATEGORY_ID}) に紐づく商品総数: {TOTAL_PRODUCTS_COUNT:,} 件")
        
        reclassified_count = 0
        
        # product_countを減らすためのリスト（後でまとめて更新）
        parent_product_count_changes = {pid: 0 for pid in parent_ids.values()}
        
        try:
            with transaction.atomic():
                # 処理対象の商品をチャンクで取得し、メモリ負荷を軽減
                products_to_reclassify = Product.objects.filter(final_category_id=OTHER_CATEGORY_ID).iterator()
                
                for product in products_to_reclassify:
                    # **修正点: product.name を product.product_name に変更**
                    # product.product_name が存在しない場合は product.title など他のフィールドを試す必要があります。
                    product_name = getattr(product, 'product_name', getattr(product, 'title', '')) # 'product_name'がなければ'title'を試す
                    
                    product_text = f"{product_name} {product.description}".lower() if product.description else product_name.lower()
                    
                    new_category_id = None
                    
                    # キーワードチェックを優先度の高いものから順に行う
                    for target_id, keywords in KEYWORD_MAP.items():
                        if any(keyword in product_text for keyword in keywords):
                            new_category_id = target_id
                            break  # 最初に見つかったカテゴリに分類

                    if new_category_id is not None:
                        # カテゴリIDを更新
                        Product.objects.filter(id=product.id).update(final_category_id=new_category_id)
                        
                        # 親カテゴリの product_count 増加を記録
                        parent_product_count_changes[new_category_id] += 1
                        reclassified_count += 1
                
                # 'その他'カテゴリの product_count を更新
                PrimaryCategory.objects.filter(id=OTHER_CATEGORY_ID).update(
                    product_count=F('product_count') - reclassified_count
                )
                
                # 新しい親カテゴリの product_count を更新
                for parent_id, count_change in parent_product_count_changes.items():
                    if count_change > 0:
                        PrimaryCategory.objects.filter(id=parent_id).update(
                            product_count=F('product_count') + count_change
                        )

            # 統計情報を表示
            self.stdout.write("\n--- 2. 再分類結果サマリー ---")
            self.stdout.write(self.style.SUCCESS(f"✅ 再分類された商品総数: {reclassified_count:,} 件"))
            self.stdout.write(f"⚠️ 'その他'カテゴリに残った商品: {TOTAL_PRODUCTS_COUNT - reclassified_count:,} 件")
            
            self.stdout.write("\n📈 親カテゴリ別 増加数:")
            for name, pid in parent_ids.items():
                self.stdout.write(f"   -> {name} (ID: {pid}): +{parent_product_count_changes[pid]:,} 件")
                
            self.stdout.write(self.style.SUCCESS("\n--- 処理完了 ---"))
            self.stdout.write(f"✅ 'その他'カテゴリの再分類が成功しました。")

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"重大なエラーが発生しました: {e}。トランザクションはロールバックされました。"))