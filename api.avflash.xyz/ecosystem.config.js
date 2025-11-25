module.exports = {
  apps: [{
    name: 'avflash-django-api',
    // Gunicornのパスを直接指定
    script: '/var/www/avflash_django/venv/bin/gunicorn',
    // Gunicornの引数をargsで指定
    args: ['-w', '1', '-b', '127.0.0.1:8000', 'config.wsgi:application'],
    // 仮想環境のPythonをインタープリタとして指定
    interpreter: '/var/www/avflash_django/venv/bin/python',
    watch: false,
    // 環境変数ブロックで確実にロケールを設定
    env: {
      LANG: 'ja_JP.UTF-8',
      LC_ALL: 'ja_JP.UTF-8',
    },
  }],
};