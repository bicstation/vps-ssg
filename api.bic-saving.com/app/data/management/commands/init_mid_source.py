import sys
from django.core.management.base import BaseCommand
from django.db.models import F, Max
from data.models import Product, MerchantSource

class Command(BaseCommand):
    help = 'ProductテーブルからユニークなMIDを取得し、MerchantSourceテーブルに初期投入します。'

    def handle(self, *args, **options):
        self.stdout.write("--- MerchantSource初期データ投入を開始 ---")

        try:
            # 1. ProductからユニークなMIDと、その中で最大の(代表的な)名前のペアを取得
            self.stdout.write("1. ProductテーブルからユニークなMID情報を抽出中...")
            
            # manufacturer_idでグループ化し、merchant_nameを代表値(Max)として取得
            unique_mids = Product.objects.values('manufacturer_id').annotate(
                mid=F('manufacturer_id'),
                name=Max('manufacturer_name') # 代表値としてMaxを使用
            ).distinct()

            self.stdout.write(f"✅ ユニークなMID情報 {len(unique_mids):,} 件を抽出完了。")

            # 2. MerchantSourceオブジェクトを作成
            sources_to_create = []
            
            # 既存のMerchantSourceを事前にロード（重複投入を防ぐため）
            existing_mids = set(MerchantSource.objects.values_list('merchant_id', flat=True))

            for item in unique_mids:
                mid_str = item['mid']
                name_str = item['name'] if item['name'] else ''

                if mid_str and mid_str not in existing_mids:
                    # 暫定的にすべてFTPソースとして設定
                    sources_to_create.append(
                        MerchantSource(
                            merchant_id=mid_str,
                            merchant_name=name_str,
                            source='FTP' # 初期設定はFTP
                        )
                    )
            
            self.stdout.write(f"-> 新規投入対象のMerchantSource: {len(sources_to_create):,} 件")

            # 3. バルクインサートでMerchantSourceに投入 (ignore_conflicts=Trueでエラー回避)
            if sources_to_create:
                # ★ 変更点: ignore_conflicts=True を追加
                MerchantSource.objects.bulk_create(sources_to_create, batch_size=5000, ignore_conflicts=True)
                self.stdout.write("✅ MerchantSourceへの初期データ投入が完了しました。")
            else:
                self.stdout.write("⚠️ 新規に投入すべきMIDは見つかりませんでした。")

            self.stdout.write("\n--- MerchantSource初期データ投入プロセスが正常に完了しました ---")

        except Exception as e:
            # エラー発生時は、ユニーク制約エラーの回避策を取ったため、
            # それ以外の致命的なエラーの場合のみsys.exit(1)を実行
            self.stderr.write(f"\n❌ 致命的なエラーが発生しました: {e}")
            sys.exit(1)