#!/bin/bash

# ==============================================================================
# Linkshare 製品マスタ同期スクリプト (sync_linkshare_master)
# ------------------------------------------------------------------------------
# 目的: Django管理コマンドを実行し、結果をログに記録する。
# 修正点: Makerモデルの正規化とProductへの紐付け (2-C, 2-D) を追加。
# ==============================================================================


# 🚨 環境設定（既に正しいパスが設定されています） 🚨
# プロジェクトのルートディレクトリ
PROJECT_ROOT="/var/www/api.bic-saving.com/app"
# 仮想環境のルートパス 
VENV_ROOT="/var/www/api.bic-saving.com/venv"
# ログファイル名 (実行日時を付加)
LOG_DIR="${PROJECT_ROOT}/log"
LOG_FILE="${LOG_DIR}/linkshare_sync_$(date +%Y%m%d_%H%M%S).log"

# 1. ログディレクトリ作成と開始ログの記録
mkdir -p "$LOG_DIR"
# 標準出力と標準エラーをログファイルと画面に同時出力 (execは一度だけ実行)
exec > >(tee -a "$LOG_FILE") 2>&1

echo "\n========================================================================"
echo "✅ [$(date +'%Y-%m-%d %H:%M:%S')] Linkshare マスター同期処理を開始します (実行ロジック順)"
echo "========================================================================"

# 2. 仮想環境をアクティベート (VENV_ROOTを使用)
source "${VENV_ROOT}/bin/activate" || { echo "❌ エラー: 仮想環境アクティベート失敗"; exit 1; }

# 3. Djangoプロジェクトディレクトリに移動
# 💡 修正箇所: 閉じ括弧 } の直前にセミコロン ; が必要
cd "$PROJECT_ROOT" || { echo "❌ エラー: プロジェクトディレクトリへの移動に失敗しました: ${PROJECT_ROOT}"; deactivate; exit 1; }

# --------------------------------------------------------------------------
# 実行順序ロジック
# --------------------------------------------------------------------------

# 1. TRUNCATE処理 (ここでは実行しないことをログで明示)
echo "--- 1. TRUNCATE 処理を実行は責任分担で各処理の前に行います ---"

# 2. FTP サブコマンド実行 (ステージング投入 & Product マージ)
echo "--- 2. FTP サブコマンド (データ取得/マージ) 実行 ---"
# FTPデータ取得
echo " -> 2-A: python manage.py import_linkshare_data --force-reload 実行"
python manage.py import_linkshare_data --force-reload || { echo "❌ エラー: ステップ 2-A 失敗"; deactivate; exit 1; }

# FTPデータマージ（productテーブル）
echo " -> 2-B: python manage.py merge_ftp_to_product 実行"
python manage.py merge_ftp_to_product || { echo "❌ エラー: ステップ 2-B 失敗"; deactivate; exit 1; }

# 🌟 【新規追加ステップ】 Maker モデルの正規化と紐付け 🌟
echo "--- 2.C: Maker モデルへの正規化と Product への紐付け ---"
# Makerデータの正規化 (Makerテーブルにデータを投入)
echo " -> 2-C: python manage.py normalize_makers 実行"
# python manage.py normalize_makers || { echo "❌ エラー: ステップ 2-C (Maker正規化) 失敗"; deactivate; exit 1; }

# Productテーブルの maker_id フィールドを Maker テーブルの ForeignKey に更新
echo " -> 2-D: python manage.py map_makers_to_products 実行"
# python manage.py map_makers_to_products || { echo "❌ エラー: ステップ 2-D (Maker紐付け) 失敗"; deactivate; exit 1; }
# --------------------------------------------------------


# 3. API サブコマンド実行 (FTPフォローアップ)
echo "--- 3. API サブコマンド (FTPフォローアップ) 実行 ---"
echo " -> 3-A: python manage.py fetch_linkshare_raw_data 実行"
python manage.py fetch_linkshare_raw_data || { echo "❌ エラー: ステップ 3-A 失敗"; deactivate; exit 1; }

echo " -> 3-B: python manage.py map_api_products 実行"
python manage.py map_api_products || { echo "❌ エラー: ステップ 3-B 失敗"; deactivate; exit 1; }


# 4. カテゴリーマッピングサブコマンド実行 (カテゴリマスタ構築)
echo "--- 4. カテゴリーマッピングサブコマンド実行(カテゴリ構築) ---"
echo " -> 4: python manage.py normalize_categories 実行"
python manage.py normalize_categories || { echo "❌ エラー: ステップ 4 失敗"; deactivate; exit 1; }


# 5. 追加マッピングサブコマンド実行 (中間テーブル作成、紐付け)
echo "--- 5. 追加マッピングサブコマンド実行(中間テーブル作成） ---"
echo " -> 5: python manage.py remap_categories_by_new_cols 実行"
python manage.py remap_categories_by_new_cols || { echo "❌ エラー: ステップ 5 失敗"; deactivate; exit 1; }


# 6. カテゴリカウント処理実行 (最終処理)
echo "--- 6. カテゴリカウント処理実行 (最終同期日時更新を含む) ---"
echo " -> 6: python manage.py update_category_counts 実行"
python manage.py update_category_counts || { echo "❌ エラー: ステップ 6 失敗"; deactivate; exit 1; }

# --------------------------------------------------------------------------
# 7. カテゴリツリーの定期クリーンアップ/整理（初期整理用コマンドは削除）
# --------------------------------------------------------------------------
echo "--- 7. カテゴリツリーの定期クリーンアップ/整理 ---"

# 商品数0のカテゴリを削除
# python manage.py cleanup_empty_categories || { echo "❌ エラー: cleanup_empty_categories 失敗"; deactivate; exit 1; }

# 重複/冗長カテゴリの削除
# python manage.py delete_redundant_categories || { echo "❌ エラー: delete_redundant_categories 失敗"; deactivate; exit 1; }

# 誤配置商品の再分類（重要）
# python manage.py reassign_misplaced_products || { echo "❌ エラー: reassign_misplaced_products 失敗"; deactivate; exit 1; }

# ブランドや雑多な商品の再分類
# python manage.py reassign_brand_and_misc_products || { echo "❌ エラー: reassign_brand_and_misc_products 失敗"; deactivate; exit 1; }

# 雑多カテゴリの統合
# python manage.py consolidate_misc_categories || { echo "❌ エラー: consolidate_misc_categories 失敗"; deactivate; exit 1; }


# --------------------------------------------------------------------------
# 最終処理（終了処理）
# --------------------------------------------------------------------------
# 💡 最後のコマンドの終了ステータスを取得
COMMAND_STATUS=$? 

# ディアクティベート
deactivate

echo -e "\n========================================================================"
if [ "$COMMAND_STATUS" -eq 0 ]; then
    echo "✅ [$(date +'%Y-%m-%d %H:%M:%S')] マスター同期処理が正常に終了しました (全ステップ完了)。"
else
    echo "❌ [$(date +'%Y-%m-%d %H:%M:%S')] マスター同期処理が異常終了しました (Exit Code: $COMMAND_STATUS)。詳細はログを確認してください。"
fi
echo "========================================================================"

exit "$COMMAND_STATUS"