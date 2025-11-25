# data/management/commands/backfill_product_domains_optimized.py

from django.core.management.base import BaseCommand
from django.db import transaction
from urllib.parse import urlparse, parse_qs, unquote
from data.models import Product 

# 処理バッチサイズを定義（DBの性能に応じて調整してください）
BATCH_SIZE = 10000 

def extract_domain_from_affiliate_link(affiliate_url: str) -> str | None:
    """
    LinkShareのトラッキングリンクから最終的なリンク先ドメインを抽出する。
    murlパラメータを解析し、デコードする。
    """
    if not affiliate_url:
        return None
    try:
        # 1. トラッキングリンクのクエリパラメータ全体をパース
        parsed_url = urlparse(affiliate_url)
        query_params = parse_qs(parsed_url.query)
        
        # 2. 'murl' パラメータの値を取得 (LinkShare/楽天リンクの場合)
        murl_encoded_list = query_params.get('murl')
        if not murl_encoded_list:
            return None

        murl_encoded = murl_encoded_list[0]
        
        # 3. murl の値を URL デコードして、実際のリンク先URLを取得
        final_url_decoded = unquote(murl_encoded)
        
        # 4. 最終リンク先URLからドメインを抽出
        parsed_final_url = urlparse(final_url_decoded)
        domain = parsed_final_url.netloc
        
        # www. を除去して標準化する
        if domain.startswith('www.'):
            domain = domain[4:]
            
        return domain if domain else None
    
    except Exception:
        # エラー時は無視
        return None


class Command(BaseCommand):
    help = '100万件のProductテーブルに対し、バッチ処理とbulk_updateを用いて高速にdomain_nameを埋めます。'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('--- [Productドメイン名バックフィル処理開始 (最適化版)] ---'))
        
        # アフィリエイトリンクが格納されているカラム名を指定
        LINK_FIELD = 'product_url' 

        # 処理対象のレコード (まだdomain_nameが空で、product_urlがあるもの)
        products_queryset = Product.objects.filter(
            domain_name__isnull=True
        ).exclude(**{f'{LINK_FIELD}__isnull': True}).exclude(**{f'{LINK_FIELD}': ''}).iterator(chunk_size=BATCH_SIZE)
        
        
        total_processed_count = 0
        products_to_update = []
        
        self.stdout.write(f'バッチサイズ: {BATCH_SIZE}件')

        # トランザクションとバルク更新でDB負荷を軽減
        with transaction.atomic():
            for product in products_queryset:
                affiliate_link = getattr(product, LINK_FIELD)
                
                # ドメインを抽出
                extracted_domain = extract_domain_from_affiliate_link(affiliate_link)
                
                if extracted_domain:
                    # メモリ内のオブジェクトにドメイン名をセット
                    product.domain_name = extracted_domain
                    products_to_update.append(product)
                
                # バッチサイズに達したら一括更新
                if len(products_to_update) >= BATCH_SIZE:
                    Product.objects.bulk_update(products_to_update, ['domain_name'])
                    total_processed_count += len(products_to_update)
                    self.stdout.write(f'-> {total_processed_count}件処理完了 ({len(products_to_update)}件のバッチ更新)')
                    products_to_update = [] # リストをクリア

            # 最後に残ったレコードを一括更新
            if products_to_update:
                Product.objects.bulk_update(products_to_update, ['domain_name'])
                total_processed_count += len(products_to_update)
                self.stdout.write(f'-> {total_processed_count}件処理完了 (最終バッチ)')

        self.stdout.write(self.style.SUCCESS(f'    -> 完了。合計 {total_processed_count}件のProductにdomain_nameを設定しました。'))
        self.stdout.write(self.style.SUCCESS('--- [Productドメイン名バックフィル処理完了] ---'))