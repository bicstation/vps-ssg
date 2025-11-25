# gunicorn.conf.py

bind = '0.0.0.0:8001'
workers = 3
wsgi_app = 'config.wsgi:application'
pidfile = '/var/run/gunicorn/avflash_django.pid'
accesslog = '/var/log/gunicorn/avflash_django_access.log'
errorlog = '/var/log/gunicorn/avflash_django_error.log'
loglevel = 'info'