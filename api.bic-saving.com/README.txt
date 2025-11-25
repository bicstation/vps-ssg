(venv) /var/www/api.bic-saving.com/app$
python manage.py sync_linkshare_all --truncate-all
python manage.py sync_linkshare_all --truncate-all

nohup python manage.py sync_linkshare_all --truncate-all > sync_log_$(date +\%Y\%m\%d_\%H\%M\%S).log 2>&1 &
nohup python manage.py sync_linkshare_all > sync_log_$(date +\%Y\%m\%d_\%H\%M\%S).log 2>&1 &

--- [マスター同期開始] 全テーブルデータのTRUNCATE処理を実行します ---
⚠️ データベースの TRUNCATE 処理を開始します...
-> 削除対象テーブル: data_productcategory, data_product, data_primarycategory
  -> data_productcategory, data_product, data_primarycategory をTRUNCATEしました。
✅ TRUNCATE 完了: 全テーブルのデータが削除されました。

✅ 全テーブルデータの TRUNCATE が完了しました。
--- TRUNCATE処理を終了します ---
(venv) /var/www/api.bic-saving.com/app$ 

# 現在のディレクトリ: /var/www/api.bic-saving.com/app

# 1. 仮想環境の有効化
# ----------------------------------------
# 仮想環境が「venv」という名前で現在のプロジェクトルート（/var/www/api.bic-saving.com/app）直下にあると仮定します。
# ほとんどの環境では、`source venv/bin/activate` です。

# Linux/macOS の場合
source venv/bin/activate
# または、ご提示いただいた「source vendor/」の続きとして、もし仮想環境が vendor ディレクトリ内にあれば:
# source venv/bin/activate 
cd api.bic-saving.com
source venv/bin/activate
cd app

# Windows (Git Bash/WSL) の場合
# source venv/Scripts/activate

# 💡 実行後の状態:
# (venv) /var/www/api.bic-saving.com/app$ 
# プロンプトの先頭に (venv) が表示され、仮想環境が有効化されます。


# 2. Django管理コマンドの実行
# ----------------------------------------
# 仮想環境が有効化されたので、マスター同期コマンドを実行できます。

(venv) /var/www/api.bic-saving.com/app$ python manage.py sync_linkshare_all

## README.txt: リンクシェア統合同期コマンド (sync_linkshare_all.py)

### 1. 概要

本コマンドは、LinkShare（現Rakuten Advertising）の商品データ同期処理を最適化するための**マスター統括スクリプト**です。

大容量データを提供する**FTPファイル**と、それ以外のデータを補完する**API通信**をインテリジェントに使い分け、**全提携広告主（MID）**の商品データを重複なく、最も効率的な方法でデータベースに投入・更新します。

---

### 2. コマンド名と実行方法

| 項目 | 詳細 |
| :--- | :--- |
| **ファイルパス** | /var/www/api.bic-saving.com/app/data/management/commands/sync_linkshare_all.py |
| **コマンド** | python manage.py sync_linkshare_all |
| **ヘルプ** | FTPとAPIのリストを比較し、処理対象を自動判断して同期を実行するマスターコマンドです。 |

---

### 3. 自動判断ロジック（処理フロー）

本コマンドのコアは、以下の計算に基づく**データソースの自動判断**です。

目的は、**FTPで処理できるMIDをAPI処理から除外**し、APIコストと処理時間を最小限に抑えることです。

#### ステップ 1. 初期リストの取得

| 名称 | 取得元 | 目的 |
| :--- | :--- | :--- |
| **リストA** (master_mids) | LinkShare API（fetch_products_and_advertisers.py 経由） | **提携している全MID**のマスターリスト。 |
| **リストD** (ftp_available_mids) | LinkShare FTPサーバー（import_linkshare_data.py 経由） | **FTPファイルが存在する**MIDのリスト。 |

#### ステップ 2. API補完対象の決定

**APIで処理すべきMIDのリスト（リストC）**を、以下の差分計算により特定します。

$$\text{リストC (API対象)} = \text{リストA (全MID)} - \text{リストD (FTP対象)}$$

#### ステップ 3. データ処理の実行

自動判断の結果に基づき、以下の2つの処理を順次実行します。

| 処理フェーズ | 実行コマンド | 処理対象 | 処理内容 |
| :--- | :--- | :--- | :--- |
| **3-1. FTPデータ処理** | call_command('import_linkshare_data') | **リストD** (FTP対象MID) | 大容量データの一括ダウンロード、解凍、DBへのバルク投入。 |
| **3-2. APIデータ補完処理** | call_command('fetch_products_and_advertisers', mid=mid) | **リストC** (API補完MID) | リストCのMIDごとに、API経由で商品データを取得し、DBにUPSERT（更新/挿入）します。 |

---

### 4. 依存関係

本コマンドは、以下の2つの**子コマンド**が同じ commands ディレクトリ内に存在し、静的メソッドが正しく実装されていることを前提としています。

1.  **`import_linkshare_data.py`** (FTP処理の実行と、`get_available_ftp_mids` の提供)
2.  **`fetch_products_and_advertisers.py`** (API処理の実行と、`get_master_mids` の提供)