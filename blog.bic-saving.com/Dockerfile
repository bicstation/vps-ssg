FROM python:3.11-slim

# OSレベルの依存関係（PostgreSQLクライアントなど）をインストール
# Djangoアプリがデータベースに接続するために必要
RUN apt-get update && apt-get install -y \
    postgresql-client \
    --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# 必要なPythonライブラリをインストール
WORKDIR /app
# プロジェクトのrequirements.txtをコンテナにコピー
COPY requirements.txt .

# requirements.txtに記載されたライブラリをインストール
# もし requirements.txt が存在しない場合、この行をコメントアウトしてください。
# RUN pip install --no-cache-dir -r requirements.txt

# アプリケーションコードをコンテナにコピー
COPY . .