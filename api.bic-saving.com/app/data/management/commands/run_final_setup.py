import sys
import time
from django.core.management.base import BaseCommand
# 必要なインポートを追加
from django.db import connection # SQLクエリ実行のためにconnectionをインポート
from django.db.models import Count, F
from django.db.models.functions import Coalesce
from data.models import Product, PrimaryCategory, ProductCategory

# sync_linkshare_allへの依存を完全に排除

class Command(BaseCommand):
    help = 'ProductとPrimaryCategoryの中間テーブルを構築し、カウントを更新します。'

    def handle(self, *args, **options):
        self.stdout.write("--- DBリレーション構築カスタムコマンドを開始 ---")

        try:
            # 1. データのロード
            self.stdout.write("1. データロードを開始...")
            all_products_iterator = Product.objects.all().iterator()
            product_count = Product.objects.count()
            self.stdout.write(f"✅ Productテーブルから {product_count:,} 件の商品データをロード準備完了。")

            category_map = {c.name: c for c in PrimaryCategory.objects.all()}
            category_name_to_id = {c.name: c.id for c in category_map.values()}
            self.stdout.write(f"✅ PrimaryCategory {len(category_map):,} 件をロード完了。")

            # 2. 中間テーブルをクリア
            self.stdout.write("\n2. ProductCategoryテーブルをクリア...")
            ProductCategory.objects.all().delete()
            self.stdout.write("✅ ProductCategoryテーブルをクリアしました。")

            # 3. リレーション生成
            self.stdout.write("\n3. リレーションデータの生成を開始（メモリ上で実行）...")
            
            unique_relations_set = set()
            total_relations = 0

            start_time = time.time()
            for i, product in enumerate(all_products_iterator):
                raw_category_text = getattr(product, 'primary_category_text', '')

                if raw_category_text:
                    categories = [c.strip() for c in raw_category_text.split('~~')]
                    
                    for category_name in categories:
                        category_id = category_name_to_id.get(category_name)
                        
                        if category_id:
                            unique_relations_set.add(
                                (product.id, category_id)
                            )
                
                if (i + 1) % 500000 == 0:
                    self.stdout.write(f"     ... {i + 1:,} 件の商品処理完了 (経過時間: {time.time() - start_time:.2f}秒)")

            total_relations = len(unique_relations_set)
            self.stdout.write(f"-> 構築するリレーション総数: {total_relations:,} 件")

            # 4. データベースへ一括挿入
            if total_relations > 0:
                self.stdout.write("\n4. データベースへ一括挿入（bulk_create）を開始（最も時間がかかる処理です） ---")

                relations_to_create = [
                    ProductCategory(product_id=prod_id, primary_category_id=cat_id)
                    for prod_id, cat_id in unique_relations_set
                ]
                
                chunk_size = 10000
                insert_start_time = time.time()
                for i in range(0, len(relations_to_create), chunk_size):
                    chunk = relations_to_create[i:i + chunk_size]
                    ProductCategory.objects.bulk_create(chunk)
                    
                    if i % 500000 == 0:
                        self.stdout.write(f"     ... {i + len(chunk):,} 件まで挿入完了 (経過時間: {time.time() - insert_start_time:.2f}秒)")

                self.stdout.write("✅ ProductCategory リレーション構築完了。")
            else:
                self.stdout.write("⚠️ 構築すべきリレーションが見つかりませんでした。")


            # 5. 商品カウント更新 (最終修正ロジック: SQLクエリでORMの制約を回避)
            self.stdout.write("\n5. 商品カウント更新を開始...")
            
            # 5.1: 実行前に全てのproduct_countを0に初期化 (安全策)
            self.stdout.write("--- 5.1 PrimaryCategory 商品カウントを0に初期化 ---")
            PrimaryCategory.objects.all().update(product_count=0) 

            # 5.2: 商品カウントを集計し、SQLで安全に更新
            self.stdout.write("--- 5.2 PrimaryCategory 商品カウントをSQLで安全に更新 ---")
            
            # PostgreSQLで安全にカウントを更新するSQLクエリ
            sql = """
            UPDATE data_primarycategory AS dc
            SET product_count = COALESCE(t.count, 0)
            FROM data_primarycategory AS dc_base 
            LEFT JOIN (
                SELECT 
                    primary_category_id, 
                    COUNT(id) AS count
                FROM data_productcategory
                GROUP BY primary_category_id
            ) AS t ON dc_base.id = t.primary_category_id
            WHERE dc.id = dc_base.id;
            """
            
            with connection.cursor() as cursor:
                # LEFT JOINとCOALESCEにより、関連がないカテゴリでもNULLではなく0がセットされる
                # これが最後のNOT NULLエラーとJoined fieldエラーを同時に解決します
                cursor.execute(sql)
            
            self.stdout.write("✅ 商品カウント更新完了。")
            
            self.stdout.write("\n--- 全てのDB構築プロセスが正常に完了しました ---")

        except Exception as e:
            self.stderr.write(f"\n❌ 致命的なエラーが発生しました。ログを確認してください: {e}")
            sys.exit(1)