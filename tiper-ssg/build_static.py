import os
import requests
import json
import warnings # 警告を無視するためにインポート
from django.conf import settings
from django.template.loader import render_to_string, get_template
from django.template import Context

# InsecureRequestWarning を無効化 (verify=False使用時の警告)
warnings.filterwarnings("ignore", category=requests.packages.urllib3.exceptions.InsecureRequestWarning)

# --------------------------------------------------------------------
# 1. Django設定の初期化 (テンプレートエンジンとして利用するため)
# --------------------------------------------------------------------
settings.configure(
    TEMPLATES=[{
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(os.path.dirname(__file__), 'templates')], # templatesフォルダを参照
        'APP_DIRS': True,
    }],
    # 必要に応じて、ここで他のDjango設定（SECRET_KEYなど）をダミーで定義できます
)
settings.INSTALLED_APPS = ['django.contrib.humanize'] # 例: テンプレートタグを使う場合
settings.SECRET_KEY = 'dummy-secret-key-for-ssg' # ダミー
settings.DEBUG = False
settings.SESSION_ENGINE = 'django.contrib.sessions.backends.db'
settings.ALLOWED_HOSTS = ['*'] # 必要に応じて変更

# テンプレートのロードを可能にするため、settings.configure後に呼び出す
settings.TEMPLATES[0]['OPTIONS'] = {} # オプションを追加
settings.TEMPLATES[0]['OPTIONS']['builtins'] = ['django.templatetags.static'] # 例: staticタグを使う場合

# settings.configure後にdjango.setup()を呼び出す
try:
    from django import setup
    setup()
except ImportError:
    pass


# --------------------------------------------------------------------
# 2. 定数定義
# --------------------------------------------------------------------
# 💡 VPS内部アクセスなので、http://localhost を指定。
API_BASE_URL = "https://localhost/api/v1" 
OUTPUT_DIR = "public_static"

# --------------------------------------------------------------------
# 3. ユーティリティ関数
# --------------------------------------------------------------------
def fetch_data(endpoint):
    """
    APIからデータを取得する関数。タイムアウトを延長し、SSL検証をスキップします。
    """
    url = f"{API_BASE_URL}/{endpoint}"
    print(f"-> APIからデータを取得中: {url}")
    
    try:
        # 高負荷クエリのため、タイムアウトを180秒に設定
        # 💡 SSL検証を無効 (http接続なのにrequestsがHTTPSにフォールバックする問題対策)
        response = requests.get(url, timeout=180, verify=False) 
        response.raise_for_status() # HTTPエラーがあれば例外を発生させる
        
        print("-> データ取得成功。")
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"エラー: APIデータ取得失敗 ({url}) - {e}")
        # タイムアウトや接続エラーの場合は、ビルドを中止
        raise e

def save_html(path, content):
    """
    生成したHTMLを指定されたパスに保存する関数
    """
    full_path = os.path.join(OUTPUT_DIR, path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(content)

# --------------------------------------------------------------------
# 4. メインのビルド処理
# --------------------------------------------------------------------
def build_static_site():
    print("--- SSG ビルド開始 ---")
    
    # 出力ディレクトリを初期化
    if os.path.exists(OUTPUT_DIR):
        print(f"既存の出力ディレクトリ '{OUTPUT_DIR}' を削除します。（ただし、ここではrmtreeは実行しません）")
        # 実際には、shutil.rmtree(OUTPUT_DIR)を使います。
    os.makedirs(OUTPUT_DIR, exist_ok=True)


    # 1. 全商品データ（人気順）の取得（高負荷クエリ）
    try:
        all_products_data = fetch_data("popular-products")
        print(f"取得した商品データ数: {len(all_products_data)}")
    except Exception:
        print("ビルド処理を中断します。APIのステータスを確認してください。")
        return

    # 2. テンプレートファイルの準備（home.htmlは作成済みと想定）
    
    # 3. トップページの生成
    print("\n--- トップページの生成 ---")
    
    # テンプレートに渡すコンテキスト
    context = {
        'products': all_products_data[:24], # トップページには先頭の24件のみ
        'latest_products': all_products_data[:12], # 新着など、他のデータをAPIで取得し直すことも可能
    }
    
    # home.htmlテンプレートをレンダリング
    home_html = render_to_string('home.html', context)
    save_html("index.html", home_html)
    print("-> index.html を保存しました。")
    
    
    # 4. 個別商品ページの生成
    print("\n--- 個別商品ページの生成 ---")
    
    # APIから取得した全商品データを使って、個別ページのURLリストを生成
    product_ids = [p['api_product_id'] for p in all_products_data]
    
    # すべての個別商品の詳細APIを叩く
    for i, api_id in enumerate(product_ids[:5]): # 実行時間を短縮するため、まずは5件のみテスト
        print(f"({i+1}/{len(product_ids)}) 個別データ取得中: {api_id}")
        
        try:
            # 個別商品の詳細と関連商品データ（高負荷）を取得
            detail_data = fetch_data(f"products/{api_id}")
            
            # テンプレートに渡すコンテキスト
            context = {
                'product': detail_data['product'],
                'related_products': detail_data['related_products'],
            }
            
            # product_detail.htmlテンプレートをレンダリング（🚨注意: product_detail.htmlは未作成）
            # ダミーコンテンツを保存
            save_html(f"products/show/{api_id}.html", f"<h1>商品詳細: {api_id}</h1><p>関連商品データ取得成功。</p>")
            
        except Exception as e:
            print(f"警告: 個別ページ {api_id} のデータ取得に失敗。スキップします。エラー: {e}")
            continue
    
    print("\n--- SSG ビルド完了 ---")

if __name__ == "__main__":
    build_static_site()
