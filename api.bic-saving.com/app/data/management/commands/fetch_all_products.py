# /var/www/api.bic-saving.com/app/data/management/commands/fetch_all_products.py

from django.core.management.base import BaseCommand
import time
from django.core.management import call_command # ★ call_command のインポートが必要な可能性があります
# 既存のコマンドから必要なクラスとLinkshareApiFetcherをインポート
from .fetch_products_and_advertisers import Command as ProductFetcherCommand, LinkshareApiFetcher 

class Command(BaseCommand):
    help = 'LinkShareの全提携広告主MIDに対して商品を順次取得し、DBにUPSERTします。'
    
    SLEEP_TIME = 1 

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('--- 全広告主商品データ取得バッチを開始 ---'))
        
        # 1. 提携MIDリストを取得
        self.stdout.write(self.style.NOTICE('▶ ステップ1: 全提携広告主MIDリストを取得中...'))
        
        try:
            # LinkshareApiFetcherをインスタンス化（引数なしでOK）
            fetcher = LinkshareApiFetcher()
            
            # MIDリスト取得メソッドに stdout を渡す
            all_mids_set = fetcher.fetch_all_advertiser_mids(stdout=self.stdout.write)
            sorted_mids = sorted(list(all_mids_set))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f'❌ MIDリストの取得中に致命的なエラーが発生しました: {e}'))
            return
        
        if not sorted_mids:
            self.stderr.write(self.style.ERROR('❌ 提携MIDリストが空のため、処理を中断します。'))
            return
            
        self.stdout.write(self.style.SUCCESS(f'\n✅ 提携MID総数: {len(sorted_mids)} 件'))
        
        # 2. 各MIDに対して商品取得コマンドを実行
        total_mids_processed = 0
        total_mids = len(sorted_mids)
        
        # ProductFetcherCommandのインスタンスを事前に作成
        product_fetcher = ProductFetcherCommand(stdout=self.stdout, stderr=self.stderr) # stderrも渡す

        for mid in sorted_mids:
            total_mids_processed += 1
            self.stdout.write(self.style.WARNING(f'\n--- [処理 MID: {mid} ({total_mids_processed}/{total_mids})] 商品データ取得 ---'))
            
            try:
                # 子コマンドのhandleを呼び出す。成功/失敗ログは子コマンド側で出力される。
                product_fetcher.handle(mid=mid, keyword=None)
                
            except Exception as e:
                # 子コマンド内で致命的なエラーが発生した場合のみ、ここでキャッチしてログ出力
                self.stderr.write(self.style.ERROR(f'❌ MID {mid} の処理中にエラーが発生しました: {e}'))
                
            time.sleep(self.SLEEP_TIME) 

        self.stdout.write(self.style.NOTICE('\n--- 全広告主商品データ取得バッチが完了しました ---'))