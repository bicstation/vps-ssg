import os
import requests
import base64
import time
import json
import xmltodict # XMLをPythonの辞書に変換するために使用
from typing import List, Dict, Any, Optional

# ==============================================================================
# 接続・設定情報 (ご提示いただいた情報に基づいて設定)
# ==============================================================================

# 環境変数から設定値を取得。未設定の場合は、ご提示いただいた値をフォールバックとして使用。
LS_API_CLIENT_ID = os.getenv('LS_API_CLIENT_ID', 'ybRFc2fz6l9Wc1rDgywekOuMfBRzOyUO')
LS_API_CLIENT_SECRET = os.getenv('LS_API_CLIENT_SECRET', '2J72oAHLaIbSocWC2RaA2Wm3oZ7TuLhL')
LS_API_TOKEN_URL = os.getenv('LS_API_TOKEN_URL', 'https://api.linksynergy.com/token')
LS_API_ADVERTISER_SEARCH_URL = os.getenv('LS_API_ADVERTISER_SEARCH_URL', 'https://api.linksynergy.com/advertisersearch/1.0')
LS_ACCOUNT_ID = os.getenv('LS_ACCOUNT_ID', '3750988') 

# ==============================================================================
# ★★★ OAuth認証とAPI通信クラス ★★★
# ==============================================================================

class LinkshareApiFetcher:
    """LinkShare APIのOAuth認証と通信を担うクラス。"""
    
    def __init__(self):
        self.client_id = LS_API_CLIENT_ID
        self.client_secret = LS_API_CLIENT_SECRET
        self.token_url = LS_API_TOKEN_URL
        self.advertiser_search_url = LS_API_ADVERTISER_SEARCH_URL
        self.account_id = LS_ACCOUNT_ID
        self.access_token: Optional[str] = None
        self.token_expiry: float = 0
        
        if not all([self.client_id, self.client_secret, self.account_id]):
            raise ValueError("必要なAPI認証情報が不足しています。環境変数またはコード内の値を設定してください。")

    def _generate_token_key(self) -> str:
        """client_id:client_secret を Base64 エンコードして token-key を生成。"""
        client_credentials = f"{self.client_id}:{self.client_secret}"
        token_key_bytes = base64.b64encode(client_credentials.encode('utf-8'))
        return token_key_bytes.decode('utf-8')

    def _get_access_token(self) -> Optional[str]:
        """アクセストークンを取得または更新する（LinkShareカスタムフロー）。"""
        
        # トークンが有効期限内であれば再利用
        if self.access_token and self.token_expiry > time.time():
            return self.access_token
        
        print("-> アクセストークンを取得中...")

        token_key = self._generate_token_key()
        
        headers = {
            'Authorization': f'Bearer {token_key}', 
            'Content-Type': 'application/x-www-form-urlencoded',
        }
        
        post_data = {
            'grant_type': 'password',
            'scope': self.account_id,
        }
        
        try:
            response = requests.post(self.token_url, headers=headers, data=post_data, timeout=10)
            response.raise_for_status() 
            
            token_info = response.json()
            self.access_token = token_info.get('access_token')
            expires_in = token_info.get('expires_in', 3600)
            self.token_expiry = time.time() + expires_in - 60 
            
            print("-> ✅ アクセストークンの取得に成功しました。")
            return self.access_token
            
        except requests.exceptions.RequestException as e:
            print(f"-> ❌ トークン取得エラー: {e}")
            self.access_token = None
            return None
        except Exception as e:
            print(f"-> ❌ 予期せぬエラー: {e}")
            self.access_token = None
            return None

    def fetch_advertisers(self, keyword: Optional[str] = None) -> Optional[List[Dict[str, str]]]:
        """広告主検索APIを呼び出し、提携中の広告主一覧を取得する。"""
        
        token = self._get_access_token()
        if not token:
            return None
            
        print("\n-> 広告主検索 API にリクエスト中...")
        
        # APIが要求するAuthorizationヘッダーを使用
        headers = {
            'Authorization': f'Bearer {token}',
            'Accept': 'application/xml', # 仕様書に基づきXMLを期待
        }
        
        params = {}
        if keyword:
            params['merchantname'] = keyword
            print(f"-> キーワード: '{keyword}' で検索を実行します。")

        try:
            response = requests.get(self.advertiser_search_url, headers=headers, params=params, timeout=30)
            response.raise_for_status() 
            
            # 1. XMLをパース
            xml_content = response.content
            parsed_dict = xmltodict.parse(xml_content)
            
            # 2. 結果構造からMIDリストを抽出
            # <result><midlist>...</midlist></result> の構造を想定
            midlist = parsed_dict.get('result', {}).get('midlist', {})
            merchants_raw = midlist.get('merchant')

            if merchants_raw is None:
                print("-> ⚠️ APIは正常応答しましたが、広告主データが見つかりませんでした。")
                return []
            
            # APIが返すデータが1件のみの場合、merchants_rawは辞書になる
            if isinstance(merchants_raw, dict):
                merchants = [merchants_raw]
            # 複数件の場合、merchants_rawはリストになる
            elif isinstance(merchants_raw, list):
                merchants = merchants_raw
            else:
                print(f"-> ❌ 不正なデータ形式: {type(merchants_raw)}")
                return []

            print(f"-> ✅ {len(merchants):,} 件の広告主情報を取得しました。")
            
            # MIDとmerchantnameを整形して返す
            advertiser_list = [
                {'mid': m['mid'], 'merchantname': m['merchantname']} 
                for m in merchants
            ]
            
            return advertiser_list

        except requests.exceptions.RequestException as e:
            print(f"-> ❌ API通信エラー: {e}")
            return None
        except Exception as e:
            print(f"-> ❌ データパースエラー: {e}")
            print(f"-> 受信したXMLの冒頭:\n{xml_content[:500].decode()}")
            return None

# ==============================================================================
# ★★★ メイン処理 ★★★
# ==============================================================================

def main():
    try:
        # LinkshareApiFetcher を初期化
        fetcher = LinkshareApiFetcher()
        
        # 1. 提携中の広告主一覧を取得
        advertiser_list = fetcher.fetch_advertisers()

        if advertiser_list is None:
            print("\n🚨 広告主一覧の取得に失敗しました。認証情報またはAPIエンドポイントを確認してください。")
            return

        print("\n" + "="*50)
        print("           提携中 広告主一覧")
        print("="*50)
        print(f"| {'MID':<10} | {'広告主名':<35} |")
        print("|:-----------|:----------------------------------------|")
        
        for advertiser in advertiser_list:
            mid = advertiser['mid']
            name = advertiser['merchantname']
            print(f"| {mid:<10} | {name:<35} |")
            
        print("="*50)
        print(f"総件数: {len(advertiser_list):,} 件")
        
        # 2. (オプション) キーワード検索のテスト
        # print("\n--- キーワード検索のテスト (例: 'Rakuten') ---")
        # search_results = fetcher.fetch_advertisers(keyword="Rakuten")
        # if search_results:
        #     print(f"Rakuten関連の広告主: {len(search_results)} 件")
        #     for adv in search_results:
        #         print(f" - MID: {adv['mid']}, Name: {adv['merchantname']}")

    except ValueError as e:
        print(f"\n🚨 設定エラー: {e}")
    except Exception as e:
        print(f"\n🚨 致命的なエラーが発生しました: {e}")

if __name__ == "__main__":
    main()