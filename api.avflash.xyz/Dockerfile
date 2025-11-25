FROM python:3.11-slim

# OSレベルの依存関係（PostgreSQLクライアントなど）をインストール
RUN apt-get update && apt-get install -y \
    postgresql-client \
    --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# 必要なPythonライブラリをインストール
WORKDIR /app
COPY requirements.txt .

# requirements.txt が存在しない場合はエラーになるため、これはコメントアウトし、
# 実際にファイルがある場合のみ実行するか、VPSから取得した内容でrequirements.txtを作成してください。
# RUN pip install --no-cache-dir -r requirements.txt

# アプリケーションコードのコピー
COPY . .

# 実行コマンドは docker-compose で指定するため、ここでは CMD は省略します。