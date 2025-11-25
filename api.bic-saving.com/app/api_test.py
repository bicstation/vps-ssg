# /var/www/api.bic-saving.com/app/api_test.py

import os
import sys
import time
from data.management.commands.fetch_products_and_advertisers import LinkshareApiFetcher

# ==============================================================================
# API単体テスト用エントリーポイント
# ==============================================================================

if __name__ == '__main__':
    print("--- API単体テストを開始します ---")
    
    # 環境変数からAPIクライアント情報を取得
    if not os.getenv('LS_API_CLIENT_ID') or not os.getenv('LS_API_CLIENT_SECRET'):
        print("-> ❌ 環境変数 (LS_API_CLIENT_ID, LS_API_CLIENT_SECRET) が設定されていません。")
        sys.exit(1)
        
    fetcher = LinkshareApiFetcher()

    # 1. アクセストークン取得のテスト
    print("\n[テスト 1/2] アクセストークン取得テスト:")
    # ここでエラーが出る場合は、環境変数(LS_ACCOUNT_ID)またはOAuthヘッダーが誤っています。
    token = fetcher._get_access_token()
    
    if token:
        print(f"-> ✅ トークン取得成功: {token[:10]}... (有効期限: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(fetcher.token_expiry))})")
    else:
        print("-> ❌ トークン取得失敗。認証情報を確認してください。")
        sys.exit(1)

    # 2. Advertisers API (全MIDリスト取得) のテスト
    print("\n[テスト 2/2] Advertisers API呼び出しテスト:")
    # 404エラーが出たのはこのAPIです。
    mids = fetcher.fetch_all_advertiser_mids(stdout=print)
    
    if mids:
        print(f"-> ✅ MIDリスト取得成功。総MID数: {len(mids)} 件")
        print(f"-> サンプルMID: {list(mids)[:5]}")
    else:
        print("-> ❌ MIDリスト取得失敗。Advertisers APIのURL（現在は /advertisersearch/1.0）を確認してください。")
        
    print("\n--- API単体テストを終了します ---")