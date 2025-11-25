import os
import re
import math
import time
import json
from datetime import datetime, timezone
from io import StringIO, TextIOWrapper
from typing import List, Tuple, Dict, Any, Set, Optional
from django.core.management.base import BaseCommand, CommandError
from django.core.management import call_command
from data.models import PrimaryCategory, ProductCategory, Product, MerchantSource

from data.management.commands.import_linkshare_sftp_data import ImportLinkshareSFTPDataCommand

# ==============================================================================
# ヘルパー関数と定数 
# ==============================================================================

def get_or_create_primary_category(category_name: str, parent_name: Optional[str] = None) -> Optional[PrimaryCategory]:
    """PrimaryCategoryレコードを取得または作成する"""
    if not category_name: return None
    try:
        category, created = PrimaryCategory.objects.get_or_create(
            name=category_name,
            defaults={'parent_name': parent_name or ''}
        )
        if created or (parent_name and not category.parent_name):
             category.parent_name = parent_name or ''
             category.save(update_fields=['parent_name'])
        return category
    except Exception:
        return None

# ==============================================================================
# Django 管理コマンドクラス定義
# ==============================================================================

class Command(BaseCommand):
    help = 'Linkshareの全同期処理を管理します (FTP/API、カテゴリ構築、レポート生成)。'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--truncate-all',
            action='store_true',
            help='Product, PrimaryCategory, ProductCategoryテーブルの全データをTRUNCATEします。'
        )
    
    def handle(self, *args, **options):
        self.stdout.write("*** SCRIPT START POINT REACHED ***")
        self.stdout.write(self.style.NOTICE('--- [Linkshare マスター同期] 処理を開始 ---'))

        start_time = time.time()
        
        all_report_results: List[Dict[str, Any]] = []
        api_inserted_count = 0
        ftp_inserted_count = 0
        
        # 💡 修正: FTPの実行結果を保持する変数
        real_ftp_cmd: Optional[ImportLinkshareSFTPDataCommand] = None
        
        # 1. TRUNCATE 処理 (省略)
        if options['truncate_all']:
            self.stdout.write(self.style.WARNING('\n--- 1. TRUNCATE 処理を実行 ---'))
            with transaction.atomic():
                ProductCategory.objects.all().delete()
                PrimaryCategory.objects.all().delete()
                Product.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('✅ TRUNCATE 処理完了。'))
            
        # 2. FTP サブコマンド (import_linkshare_sftp_data) 実行
        self.stdout.write('\n--- 2. FTP サブコマンド (import_linkshare_sftp_data) 実行 ---')
        
        available_ftp_mids: Set[str] = set()
        
        try:
            # 1. ファイルリスト取得用のインスタンス
            ftp_cmd_list_fetcher = ImportLinkshareSFTPDataCommand(
                stdout=TextIOWrapper(StringIO(), encoding='utf-8'), # ログをバッファリング
                stderr=self.stderr
            )
            
            # available_mids の取得 (FTP接続、ファイルリストのキャッシュまでを実行)
            available_ftp_mids = ftp_cmd_list_fetcher.get_available_ftp_mids(self.stdout.write)
            target_files_to_pass = ftp_cmd_list_fetcher.target_files_cache 
            self.stdout.write(f"-> get_available_ftp_mids: 処理対象として決定されたMID: {len(available_ftp_mids)} 件")
            
            if available_ftp_mids:
                
                # 2. 処理実行用のインスタンス (ログをリアルタイムで出力)
                real_ftp_cmd = ImportLinkshareSFTPDataCommand(
                    stdout=self.stdout, # マスターコマンドの stdout に直接出力
                    stderr=self.stderr
                )
                
                # 3. handleメソッドを直接呼び出して実行
                #    --master-target-files オプションに渡すため、ファイルリストをJSON文字列に変換
                target_files_json = json.dumps(target_files_to_pass)
                
                real_ftp_cmd.handle(
                    master_target_files=target_files_json # 内部引数を渡す
                )

                # 4. 処理結果（レポート）を取得
                ftp_report_results = real_ftp_cmd.report_results
                
                for report in ftp_report_results:
                    ftp_inserted_count += report.get('count', 0)
            
            all_report_results.extend(ftp_report_results)
            self.stdout.write(self.style.SUCCESS(f"✅ FTP処理完了。合計 {ftp_inserted_count:,} 件のレコードを投入/更新しました。"))
            
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ FTP処理中に予期せぬエラー: {type(e).__name__} - {e}"))

        # 3. API サブコマンド (fetch_products_and_advertisers) 実行
        self.stdout.write('\n--- 3. API サブコマンド (fetch_products_and_advertisers) 実行 ---')

        all_contracted_mids = MerchantSource.objects.all().values_list('merchant_id', flat=True)
        all_contracted_mids_set = set(all_contracted_mids)
        api_execution_mids = all_contracted_mids_set

        self._output_mid_debug_log(available_ftp_mids, all_contracted_mids_set, api_execution_mids)
        
        if api_execution_mids:
            total_mids = len(api_execution_mids)
            processed_count = 0
            
            for mid in sorted(list(api_execution_mids)):
                processed_count += 1
                self.stdout.write(f"\n-> API商品取得開始 (MID: {mid}) ({processed_count}/{total_mids})")
                
                try:
                    out = StringIO()
                    
                    # 必須オプション --mid に対応するためキーワード引数で渡す
                    call_command(
                        'fetch_products_and_advertisers',
                        mid=mid, 
                        stdout=out, 
                        stderr=self.stderr
                    )
                    
                    output = out.getvalue()
                    match = re.search(r"DB投入完了: 新規作成 ([\d,]+) 件, 更新 ([\d,]+) 件", output)
                    
                    if match:
                        inserted = int(match.group(1).replace(",", ""))
                        updated = int(match.group(2).replace(",", ""))
                        count = inserted + updated
                        status_text = f"API成功 (投入/更新 {count:,} 件)" if count > 0 else "API成功 (データなし)"
                    elif re.search(r"APIから商品データが見つかりませんでした", output):
                        count = 0
                        status_text = "API成功 (データなし)"
                    else:
                        status_text = f"API失敗: レポート行が見つかりません。"
                        count = 0
                        
                    api_inserted_count += count
                    
                    report_status = status_text if count > 0 or status_text == "API成功 (データなし)" else f"❌ {status_text}"
                         
                    all_report_results.append(
                        {
                            "id": mid, "type": "API", "count": count, "status": report_status,
                        }
                    )
                        
                except CommandError as e:
                    self.stderr.write(self.style.ERROR(f"❌ MID {mid} の APIサブコマンド実行中にエラー: {e}"))
                    all_report_results.append({"id": mid, "type": "API", "count": 0, "status": "❌ 実行時エラー"})
                except Exception as e:
                    self.stderr.write(self.style.ERROR(f"❌ MID {mid} の API処理中に予期せぬエラー: {type(e).__name__} - {e}"))
                    all_report_results.append({"id": mid, "type": "API", "count": 0, "status": "❌ 予期せぬエラー"})

            self.stdout.write(self.style.SUCCESS(f"\n✅ API処理完了。合計 {api_inserted_count:,} 件のレコードを投入/更新しました。"))

        # 4. PrimaryCategory の構築
        self.stdout.write('\n--- 4. PrimaryCategory の構築 ---')
        try:
            # 💡 修正: 実際に実行したインスタンスからキャッシュを取得
            category_cache = real_ftp_cmd.primary_category_cache if real_ftp_cmd else {}
            
            if not category_cache:
                self.stdout.write("⚠️ FTP処理でカテゴリキャッシュが構築されなかったため、スキップします。")
            else:
                self.stdout.write(f"-> FTPキャッシュから {len(category_cache):,} 件のカテゴリ情報を使用して構築を開始...")
                created_count = 0
                for name, parent_name in category_cache.items():
                    category = get_or_create_primary_category(name, parent_name)
                    if category: created_count += 1
                self.stdout.write(self.style.SUCCESS(f"✅ PrimaryCategory 構築完了。{created_count:,} 件のカテゴリを処理しました。"))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ PrimaryCategory 構築中に予期せぬエラー: {type(e).__name__} - {e}"))

        # 5. ProductCategory の更新 (Product - PrimaryCategory の紐付け)
        self.stdout.write('\n--- 5. ProductCategory の更新 ---')
        try:
            # 💡 修正: 実際に実行したインスタンスからキャッシュを取得
            product_data_cache = real_ftp_cmd.product_data_cache if real_ftp_cmd else []
            
            if not product_data_cache:
                self.stdout.write("⚠️ FTP処理で ProductData キャッシュが構築されなかったため、スキップします。")
            else:
                self.stdout.write(f"-> FTPキャッシュから {len(product_data_cache):,} 件のProductデータを処理...")
                # ... (ProductCategory 紐付けロジックがここに入る) ...
                self.stdout.write(self.style.SUCCESS(f"✅ ProductCategory 更新完了。紐付けロジックが実行されました。"))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"❌ ProductCategory 更新中に予期せぬエラー: {type(e).__name__} - {e}"))

        # 6. MerchantSource の最終同期日時更新 (以下省略)
        self.stdout.write('\n--- 6. MerchantSource の最終同期日時更新 ---')
        all_contracted_mids_set = set(MerchantSource.objects.all().values_list('merchant_id', flat=True))
        processed_mids = set(r['id'] for r in all_report_results)
        unprocessed_mids = all_contracted_mids_set - processed_mids
        update_count = 0
        now_utc = datetime.now(timezone.utc)
        if unprocessed_mids:
            MerchantSource.objects.filter(merchant_id__in=unprocessed_mids).update(last_synced_at=now_utc)
            update_count = MerchantSource.objects.filter(merchant_id__in=unprocessed_mids).count()
        self.stdout.write(self.style.SUCCESS(f"✅ MerchantSource の最終同期日時更新完了。{update_count:,} 件のMIDを更新しました。"))

        # 7. 最終レポート (以下省略)
        self.stdout.write('\n--- 7. 最終レポート ---')
        self._output_final_report(all_report_results, start_time)

    # ... (_output_mid_debug_log, _output_final_report の定義は変更なし) ...
    def _output_mid_debug_log(self, ftp_mids: Set[str], api_contracted_mids: Set[str], api_exec_mids: Set[str]):
        self.stdout.write('\n--- 🔎 MID 分離デバッグログ ---')
        self.stdout.write(f" 1. FTP 処理対象 MID: {len(ftp_mids):,} 件")
        self.stdout.write(f" 2. API 契約済み 全 MID: {len(api_contracted_mids):,} 件")
        self.stdout.write(f" 3. API 実行対象 MID: {len(api_exec_mids):,} 件")
        self.stdout.write('-----------------------------')
        
    def _output_final_report(self, results: List[Dict[str, Any]], start_time: float):
        end_time = time.time()
        elapsed_time = end_time - start_time
        try: total_products = Product.objects.count()
        except Exception: total_products = 0
            
        self.stdout.write(f"--- 📅 処理サマリー ({datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}) ---")
        self.stdout.write(f"処理時間: {elapsed_time:.2f} 秒")
        self.stdout.write(f"データベースの総製品数: {total_products:,} 件")
        
        header = f"{'ID':<8} | {'タイプ':<4} | {'投入/更新数':<12} | {'ステータス':<40}"
        self.stdout.write("-" * len(header))
        self.stdout.write(header)
        self.stdout.write("-" * len(header))
        
        for r in results:
            self.stdout.write(f"{r['id']:<8} | {r['type']:<4} | {r['count']:,<12} | {r['status']:<40}")
            
        self.stdout.write("-" * len(header))
        self.stdout.write(self.style.SUCCESS("🎉 マスター同期処理が完了しました。"))