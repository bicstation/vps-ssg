# PHP FPMのベースイメージを 8.3 に統一
FROM php:8.3-fpm-alpine

# 必要なシステムパッケージとPHP拡張機能のインストール
RUN apk add --no-cache \
    postgresql-dev \
    git \
    curl \
    libxml2-dev \
    # MySQL接続のために必要
    mysql-client \
    # 必要なPHP拡張機能をインストール
    && docker-php-ext-install pdo pdo_mysql 

# 作業ディレクトリの設定
WORKDIR /var/www/html

# 権限の設定
RUN chown -R www-data:www-data /var/www/html

# 実行コマンドの指定 (php-fpmを起動)
CMD ["php-fpm"]