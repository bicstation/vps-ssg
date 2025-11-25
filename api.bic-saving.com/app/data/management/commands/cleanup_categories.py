# /var/www/api.bic-saving.com/app/data/management/commands/cleanup_categories.py

from django.core.management.base import BaseCommand
from data.models import PrimaryCategory, SecondaryCategory
from django.db.models import Count
from django.db import transaction

class Command(BaseCommand):
    help = 'Cleans up duplicate PrimaryCategory and SecondaryCategory records before applying unique constraint on "name".'

    def cleanup_duplicates(self, CategoryModel, through_model_attr, verbose_name):
        self.stdout.write(self.style.NOTICE(f"--- {verbose_name} のクリーンアップを開始 ---"))
        
        # nameでグループ化し、重複しているものを見つける
        duplicates = CategoryModel.objects.values('name').annotate(name_count=Count('id')).filter(name_count__gt=1)

        if not duplicates:
            self.stdout.write(f"-> {verbose_name} に重複はありませんでした。")
            return 0

        total_deleted = 0
        
        for item in duplicates:
            cat_name = item['name']
            
            # 同じ名前を持つ全レコードを取得し、IDが最小のもの（=最古のもの）をマスターとする
            all_cats = CategoryModel.objects.filter(name=cat_name).order_by('id')
            master_cat = all_cats.first() 
            cats_to_delete = all_cats.exclude(id=master_cat.id)
            
            self.stdout.write(self.style.WARNING(f"カテゴリ名: '{cat_name}' の重複 ({len(cats_to_delete)} 件) を修正中..."))
            
            # 削除対象のレコードに紐づくリレーションをマスターに付け替えて削除
            for duplicate_cat in cats_to_delete:
                related_manager = getattr(duplicate_cat, through_model_attr)
                
                # リレーションをマスターに付け替え
                if CategoryModel == PrimaryCategory:
                    updated_count = related_manager.filter(primary_category=duplicate_cat).update(primary_category=master_cat)
                else:
                    updated_count = related_manager.filter(secondary_category=duplicate_cat).update(secondary_category=master_cat)
                
                # 重複カテゴリを削除
                duplicate_cat.delete()
                self.stdout.write(f"  - ID {duplicate_cat.id} を削除し、ID {master_cat.id} に統合しました。（リレーション {updated_count} 件更新）")
                total_deleted += 1

        self.stdout.write(self.style.SUCCESS(f"--- {verbose_name} のクリーンアップ完了。合計 {total_deleted} 件削除 ---"))
        return total_deleted

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write(self.style.MIGRATE_HEADING('--- カテゴリ重複レコードのクリーンアップ処理を開始 ---'))
        
        # 主カテゴリのクリーンアップ
        self.cleanup_duplicates(PrimaryCategory, 'productcategory_set', '主カテゴリ')
        
        # 副カテゴリのクリーンアップ
        self.cleanup_duplicates(SecondaryCategory, 'productsecondarycategory_set', '副カテゴリ')
        
        self.stdout.write(self.style.MIGRATE_HEADING('\n✅ カテゴリ重複レコードの統合が完了しました。'))
        # ★ 修正済み: MIGRATE_SUCCESSをSUCCESSに変更
        self.stdout.write(self.style.SUCCESS('次のステップに進んでください。'))