# core/management/commands/load_items.py

from django.core.management.base import BaseCommand
import csv
import os
from datetime import datetime
from django.db import transaction
import re

# すべてのモデルをインポート
from core.models import Item, Brand, Cast, Label, Tag, Series 

# --------------------------------------------------------------------------
# ヘルパー関数群
# --------------------------------------------------------------------------

# HTMLリンクからテキストを抽出するヘルパー関数
def extract_link_text(html_string):
    if not html_string:
        return None
    # <a>...</a> の間のテキストを抽出する正規表現: >テキスト</a>
    match = re.search(r'>([^<]+)</a>', html_string)
    if match:
        return match.group(1).strip()
    return None

# HTMLリンクからURLを抽出するヘルパー関数 (affiliate_url 用)
def extract_affiliate_url(html_string):
    if not html_string:
        return None
    
    # <a>タグの href="..." 属性の値を抽出する正規表現
    # (例: <a href="URL?atv=..." ... >)
    match = re.search(r'href="([^"]+)"', html_string) 
    if match:
        return match.group(1).strip()
    return None


class Command(BaseCommand):
    help = 'CSVファイルから作品データをインポートし、リレーションを構築します'

    def add_arguments(self, parser):
        parser.add_argument('csv_file', type=str, help='インポートするCSVファイルのパス')

    def handle(self, *args, **options):
        csv_file_path = options['csv_file']
        
        if not os.path.exists(csv_file_path):
            self.stderr.write(self.style.ERROR(f'ファイルが見つかりません: {csv_file_path}'))
            return

        self.stdout.write(self.style.SUCCESS(f'CSVファイルの読み込みを開始します: {csv_file_path}'))
        
        # ファイルを2回読み込むため、DictReaderの処理を分ける
        with open(csv_file_path, 'r', encoding='utf-8') as file:
            # トータルカウント取得
            reader_count = csv.DictReader(file)
            total_items = sum(1 for row in reader_count)
            
            file.seek(0)
            reader = csv.DictReader(file)
            
            with transaction.atomic():
                for i, row in enumerate(reader, 1):
                    if i % 100 == 0 or i == total_items:
                        self.stdout.write(f'--- 処理中: {i}/{total_items} 件 ---')

                    product_id = row.get('商品ID')
                    if not product_id:
                        self.stderr.write(self.style.WARNING(f'スキップ: 商品IDが空です (行 {i})'))
                        continue
                    
                    # ----------------------------------------------------
                    # 1. 外部キー (ForeignKey) の処理 (Brand, Label, Series)
                    # ----------------------------------------------------
                    
                    # Brand (メーカー): 'ブランド' カラムを使用
                    brand_name = row.get('ブランド') 
                    brand_instance = None
                    if brand_name:
                        brand_instance, _ = Brand.objects.get_or_create(name=brand_name.strip())

                    # Label (レーベル): 'どれでもバナー レーベル作品一覧' から抽出
                    label_link_str = row.get('どれでもバナー レーベル作品一覧')
                    label_name = extract_link_text(label_link_str)
                    label_instance = None
                    if label_name:
                        label_instance, _ = Label.objects.get_or_create(name=label_name)

                    # Series (シリーズ): 'どれでもバナー シリーズ作品一覧' から抽出
                    series_link_str = row.get('どれでもバナー シリーズ作品一覧')
                    series_name = extract_link_text(series_link_str)
                    series_instance = None
                    if series_name:
                        series_instance, _ = Series.objects.get_or_create(name=series_name)

                    # ----------------------------------------------------
                    # 2. 多対多 (ManyToManyField) の処理 (Cast, Tag)
                    # ----------------------------------------------------

                    # Cast (出演者): '出演' カラムを使用し、'/' と ',' の両方に対応
                    cast_list = []
                    cast_names_str = row.get('出演')
                    if cast_names_str:
                        # スラッシュとカンマを区切り文字として統一し、分割
                        cast_names = re.split(r'[/\s,]+', cast_names_str) 
                        
                        for name in cast_names:
                            clean_name = name.split('(')[0].strip() # (Yuma Sakura)などを削除
                            if clean_name:
                                cast_instance, _ = Cast.objects.get_or_create(name=clean_name)
                                cast_list.append(cast_instance)

                    # Tag (タグ): 'どれでもバナー タグ作品一覧' から複数のタグを抽出
                    tags_list = []
                    tag_link_str = row.get('どれでもバナー タグ作品一覧')
                    if tag_link_str:
                        # すべての <a>タグ内のテキストを抽出する（タグ名として扱う）
                        tag_matches = re.findall(r'>([^<]+)</a>', tag_link_str) 
                        
                        for name in tag_matches:
                            tag_name = name.strip()
                            if tag_name:
                                tag_instance, _ = Tag.objects.get_or_create(name=tag_name)
                                tags_list.append(tag_instance)

                    # ----------------------------------------------------
                    # 3. アフィリエイトリンクの抽出 (最重要)
                    # ----------------------------------------------------
                    affiliate_html = row.get('どれでもバナー ジャケット表(小)+タイトル型')
                    affiliate_url = extract_affiliate_url(affiliate_html)


                    # ----------------------------------------------------
                    # 4. Item (作品) の作成または更新
                    # ----------------------------------------------------
                    
                    # 日付のパース
                    release_date_str = row.get('配信日')
                    release_date = None
                    if release_date_str:
                        try:
                            release_date = datetime.strptime(release_date_str, '%Y-%m-%d').date()
                        except ValueError:
                            self.stderr.write(self.style.WARNING(f'日付パースエラー: {release_date_str} (商品ID: {product_id})'))

                    # Item の作成・更新
                    item_instance, created = Item.objects.update_or_create(
                        product_id=product_id,
                        defaults={
                            'title': row.get('タイトル', ''),
                            'price': int(row.get('レンタル視聴を含む最低価格[税込]', 0)) if row.get('レンタル視聴を含む最低価格[税込]') else None,
                            'release_date': release_date,
                            'is_published': True, # 公開状態の明確なカラムがないため、一旦True
                            'image_url': row.get('広告用画像URL(他に1.jpg[ジャケット表大]、2.jpg[ジャケット裏大]、c1.jpgからcキャプチャ画像数.jpg[キャプチャ画像]も利用できます)'),
                            'caption_count': int(row.get('キャプチャ画像数', 0)),
                            'comment': row.get('コメント'),
                            'runtime': int(row.get('収録時間', 0)) if row.get('収録時間') else None,
                            'category': row.get('カテゴリー名'),
                            
                            # ★ アフィリエイトリンクの格納 ★
                            'affiliate_url': affiliate_url,

                            # ForeignKeyの割り当て
                            'brand': brand_instance,
                            'label': label_instance,
                            'series': series_instance,
                        }
                    )
                    
                    # 5. 多対多 (ManyToManyField) の割り当て
                    item_instance.cast.set(cast_list)
                    item_instance.tags.set(tags_list)
                    
                    if created:
                        self.stdout.write(self.style.SUCCESS(f'作成: {product_id}'))

        self.stdout.write(self.style.SUCCESS('作品データのインポートが完了しました。'))