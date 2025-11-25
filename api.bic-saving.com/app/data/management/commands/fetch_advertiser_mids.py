# 
# /var/www/api.bic-saving.com/app/data/management/commands/fetch_advertiser_mids.py
# 


import sys
from django.core.management.base import BaseCommand
# 既存のAPIフェッチャークラスをインポート
# 注: fetch_products_and_advertisers.py と同じディレクトリ構造にあるため、相対インポートを使用
from .fetch_products_and_advertisers import LinkshareApiFetcher

class Command(BaseCommand):
    help = 'LinkShare APIから提携している全ての広告主（マーチャントID/MID）の一覧を取得し表示します。'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('--- LinkShare API 提携広告主MIDリストの取得を開始 ---'))
        
        fetcher = LinkshareApiFetcher()
        
        # LinkshareApiFetcherクラスのメソッドを使ってMIDリストを取得
        mids = fetcher.fetch_all_advertiser_mids(stdout=self.stdout.write)
        
        if not mids:
            self.stderr.write(self.style.ERROR('❌ MIDリストの取得に失敗しました。認証情報または提携広告主の有無を確認してください。'))
            return

        # 成功時の出力
        self.stdout.write(self.style.SUCCESS(f'\n✅ 提携広告主MID: 合計 {len(mids)} 件'))
        self.stdout.write(self.style.SUCCESS('-' * 20))
        
        # リストをソートして表示
        sorted_mids = sorted(list(mids))
        for mid in sorted_mids:
            # 広告主名は fetch_all_advertiser_mids では取得できないため、MIDのみを出力します。
            self.stdout.write(f'MID: {mid}')
            
        self.stdout.write(self.style.NOTICE('--- 処理を終了します ---'))