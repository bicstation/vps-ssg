# data/management/commands/update_makers.py

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Count, Q
from django.utils.text import slugify
from data.models import Product, Maker, ProductFtpStaging 
from django.db.models import F

class Command(BaseCommand):
    help = 'Productテーブルのmanufacturer_nameを利用してMakerマスタを作成・修正し、Productの外部キーを紐づけます。'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('--- [メーカーデータ移行処理開始] ---'))

        # ----------------------------------------------------------------------
        # 1. Makerマスタの作成 (Product.manufacturer_name からデータを取得)
        # ----------------------------------------------------------------------
        self.stdout.write('1. ユニークなメーカー名からMakerマスタを作成...')
        
        unique_maker_names = Product.objects.filter(
            manufacturer_name__isnull=False
        ).exclude(manufacturer_name='').values_list('manufacturer_name', flat=True).distinct()

        new_makers_count = 0
        
        with transaction.atomic():
            for name in unique_maker_names:
                # ★強化ポイントA: スラッグ生成の前に Maker ID に依存しないベーススラッグを確定
                base_slug = slugify(name)
                
                # スラッグが空の場合、代替の安全なスラッグを生成
                if not base_slug:
                    # nameからアルファベットや数字のみを抽出し、ない場合は 'maker' を使用
                    safe_slug_base = ''.join(c for c in name if c.isalnum()).lower()[:10]
                    base_slug = safe_slug_base if safe_slug_base else 'maker'


                # スラッグ衝突回避 (新規作成時)
                slug = base_slug
                original_slug = base_slug
                i = 1
                while Maker.objects.filter(slug=slug).exists():
                    slug = f"{original_slug}-{i}"
                    i += 1
                
                # get_or_create を使用
                maker, created = Maker.objects.get_or_create(
                    name=name,
                    defaults={'slug': slug}
                )
                if created:
                    new_makers_count += 1
                
                # ★強化ポイントB: 既存のMakerのスラッグが不適切な場合に修正するロジック★
                # 不適切なスラッグの判定: スラッグが空、ハイフンのみ、またはハイフンと数字で始まる (例: "-43")
                needs_fix = (
                    maker.slug == '' or
                    maker.slug == '-' or
                    (maker.slug.startswith('-') and maker.slug[1:].isdigit())
                )
                
                if not created and needs_fix:
                    # 確実にユニークにするため Maker ID を付与
                    new_slug = f"{base_slug}-{maker.id}"
                    
                    # 衝突チェックは、IDが付いているため不要と見なす

                    if maker.slug != new_slug:
                        maker.slug = new_slug
                        maker.save(update_fields=['slug'])

        self.stdout.write(self.style.SUCCESS(f'    -> 完了。{new_makers_count}件の新規Makerを作成、既存Makerのスラッグを修正。'))


        # ----------------------------------------------------------------------
        # 2. Productの外部キー紐付け (高速な一括更新ロジック)
        # ----------------------------------------------------------------------
        self.stdout.write('2. Productの外部キー (Product.maker) を紐付け...')
        
        updated_products_count = 0
        
        # トランザクションを維持
        with transaction.atomic():
            makers_to_link = Maker.objects.all()
            
            for maker in makers_to_link:
                updated = Product.objects.filter(
                    maker__isnull=True, 
                    manufacturer_name=maker.name
                ).update(maker_id=maker.id) 
                
                updated_products_count += updated

        self.stdout.write(self.style.SUCCESS(f'    -> 完了。{updated_products_count}件のProductを紐付け。'))
        
        # ----------------------------------------------------------------------
        # 3. Maker.product_count の更新 (ロジックは変更なし)
        # ----------------------------------------------------------------------
        self.stdout.write('3. MakerのProduct件数を更新...')

        maker_count_updates = 0
        
        maker_counts = Maker.objects.annotate(
            total_products=Count('products', filter=Q(products__id__isnull=False))
        )
        
        with transaction.atomic():
            for maker in maker_counts:
                if maker.product_count != maker.total_products:
                    maker.product_count = maker.total_products
                    maker.save(update_fields=['product_count'])
                    maker_count_updates += 1

        self.stdout.write(self.style.SUCCESS(f'    -> 完了。{maker_count_updates}件のMakerのproduct_countを更新。'))

        # ----------------------------------------------------------------------
        self.stdout.write(self.style.SUCCESS('--- [メーカーデータ移行処理完了] ---'))