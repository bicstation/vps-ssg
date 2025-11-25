# /var/www/api.bic-saving.com/app/data/management/commands/cleanup_empty_categories.py

# ==============================================================================
# 📄 スクリプト説明: PrimaryCategoryの冗長ノード検出
# ==============================================================================
# 目的: 
#   商品数がゼロ (product_count = 0) であり、かつ、他のカテゴリの親としても
#   使用されていない (ツリーの末端にある) 冗長なカテゴリノードを検出する。
#   これらは、以前のデータロードプロセスで作成された、接続に失敗した
#   "孤立ノード" である可能性が高い。
# 
# 処理概要:
#   1. product_count = 0 のカテゴリをすべて取得する。
#   2. その中で、ForeignKeyリレーション (children) を逆引きし、子カテゴリを持たないものをフィルタリングする。
#   3. 検出されたカテゴリをID、名前、親IDと共にレポートとして出力する。
# ==============================================================================

from django.core.management.base import BaseCommand
from django.db.models import Count, Q
from django.db import connection

# 💡 モデルのインポート
from data.models import PrimaryCategory 

class Command(BaseCommand):
    help = '商品数ゼロで、子を持たない冗長なPrimaryCategoryノードを検出します。'

    def handle(self, *args, **options):
        self.stdout.write("--- 1. PrimaryCategory 冗長ノード検出を開始 ---")
        
        # 1. product_count = 0 のカテゴリをフィルタリング
        # 2. 逆リレーション 'children' (related_name) を使って、子カテゴリ数 (num_children) を注釈付け
        self.stdout.write("🔍 商品数ゼロのカテゴリと、その子カテゴリ数を集計中...")

        target_categories = PrimaryCategory.objects.filter(
            product_count=0
        ).annotate(
            num_children=Count('children') # children は PrimaryCategory の parent フィールドの related_name
        )

        # 3. フィルタリング: 子カテゴリがゼロ (num_children=0) のノードのみを対象とする
        # これは、商品が紐づいておらず、かつ、ツリーの分岐点でもないノードを意味します。
        redundant_categories = target_categories.filter(
            num_children=0
        ).order_by('name')

        total_redundant = redundant_categories.count()
        
        self.stdout.write(f"✅ 商品数ゼロのカテゴリ (ツリー末端または孤立) の検出数: {total_redundant:,} 件")

        if total_redundant == 0:
            self.stdout.write(self.style.SUCCESS("🎉 冗長な孤立ノードは検出されませんでした。ツリーはクリーンな状態です。"))
            return

        # 4. レポート出力
        self.stdout.write(self.style.WARNING("\n--- 2. 冗長カテゴリ ノード詳細レポート ---"))
        self.stdout.write(self.style.WARNING("（これらは削除または非表示が推奨されるノードです）"))
        self.stdout.write("-" * 80)
        
        # レポートのヘッダー
        self.stdout.write(f"{'ID':<10}{'Parent ID':<15}{'Category Name':<50}")
        self.stdout.write(f"{'-'*10:<10}{'-'*15:<15}{'-'*50:<50}")
        
        # データを取得して出力
        count = 0
        for cat in redundant_categories.values('id', 'name', 'parent_id')[:200]: # 上位200件のみ表示
            parent_id_str = str(cat['parent_id']) if cat['parent_id'] is not None else "[NULL]"
            self.stdout.write(f"{cat['id']:<10}{parent_id_str:<15}{cat['name']:<50}")
            count += 1
            if count >= 200:
                self.stdout.write("... 検出されたノードが多いため、上位 200 件のみを表示しています ...")
                break

        self.stdout.write(f"\n--- 3. 処理完了 ---")
        self.stdout.write(self.style.SUCCESS(
            f"レポートには合計 {total_redundant:,} 件の冗長ノードがリストされました。"
        ))
        
        self.stdout.write(self.style.NOTICE(
            "\n💡 次のステップ: このリストに基づき、SQLまたは別の管理コマンドでノードの論理削除/物理削除を実行します。"
        ))