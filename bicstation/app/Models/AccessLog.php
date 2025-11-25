<?php
// ファイル: /app/Models/AccessLog.php

namespace App\Models;

// Modelクラスを継承
use App\Models\Model;

/**
 * アクセスログを扱うモデル
 */
class AccessLog extends Model
{
    // テーブル名を指定
    protected static $tableName = 'access_logs';

    /**
     * 新しいアクセスログをデータベースに登録する (Create)
     *
     * @param array $data 登録するログデータ
     * @return int 影響を受けた行数
     */
    public static function create(array $data): int
    {
        $sql = "INSERT INTO " . self::$tableName . " (user_id, path, ip_address, user_agent, timestamp) VALUES (:user_id, :path, :ip_address, :user_agent, NOW())";
        $params = [
            ':user_id' => $data['user_id'] ?? null,
            ':path' => $data['path'] ?? null,
            ':ip_address' => $data['ip_address'] ?? null,
            ':user_agent' => $data['user_agent'] ?? null
        ];
        return self::execute($sql, $params);
    }

    /**
     * ログの総件数を取得する
     *
     * @return int ログの総件数
     */
    public static function countAll(): int
    {
        $sql = "SELECT COUNT(*) FROM " . self::$tableName;
        $result = self::query($sql);
        return (int) $result[0]['COUNT(*)'];
    }

    /**
     * 全てのアクセスログを新しい順に取得する
     *
     * @return array ログデータの配列
     */
    public static function getAll(): array
    {
        $sql = "SELECT * FROM " . self::$tableName . " ORDER BY timestamp DESC";
        return self::query($sql);
    }

    /**
     * 指定されたパスのアクセスログ件数を取得する
     *
     * @param string $path
     * @return int
     */
    public static function countByPath(string $path): int
    {
        $sql = "SELECT COUNT(*) FROM " . self::$tableName . " WHERE path = :path";
        $params = [':path' => $path];
        $result = self::query($sql, $params);
        return (int) $result[0]['COUNT(*)'];
    }

    // --- ここから新しく追加するメソッド ---

    /**
     * ページングされたログデータを取得するメソッド
     *
     * @param int $perPage 1ページあたりの件数
     * @param int $currentPage 現在のページ番号
     * @return array ログデータとページャー情報の配列
     */
    public static function getPaginatedLogs(int $perPage, int $currentPage)
    {
        // 全ログ数をカウント
        $totalLogs = self::countAll();

        // オフセットを計算
        $offset = ($currentPage - 1) * $perPage;

        // ページングされたログデータを取得
        $sql = "SELECT * FROM " . self::$tableName . " ORDER BY timestamp DESC LIMIT :limit OFFSET :offset";
        $params = [
            ':limit' => $perPage,
            ':offset' => $offset
        ];
        $logs = self::query($sql, $params);

        // ページネーション情報を生成
        $totalPages = ceil($totalLogs / $perPage);
        $pager = [
            'totalItems' => $totalLogs,
            'currentPage' => $currentPage,
            'perPage' => $perPage,
            'totalPages' => $totalPages,
            'links' => self::generatePaginationLinks($currentPage, $totalPages)
        ];

        return ['logs' => $logs, 'pager' => $pager];
    }
    
    /**
     * ページネーションリンクを生成するヘルパーメソッド
     *
     * @param int $currentPage 現在のページ番号
     * @param int $totalPages 総ページ数
     * @return string HTML形式のページネーションリンク
     */
    private static function generatePaginationLinks(int $currentPage, int $totalPages)
    {
        $html = '<ul class="pagination">';
        
        // 前のページへのリンク
        if ($currentPage > 1) {
            $prevPage = $currentPage - 1;
            $html .= "<li class='page-item'><a class='page-link' href='?page={$prevPage}'>&laquo;</a></li>";
        }

        // ページ番号リンク
        // ページ数が多い場合に全てのページを表示するとナビゲーションが長くなりすぎるため、
        // 現在のページ周辺のページ番号のみを表示するロジックを実装することも考慮してください
        for ($i = 1; $i <= $totalPages; $i++) {
            $activeClass = ($i == $currentPage) ? ' active' : '';
            $html .= "<li class='page-item{$activeClass}'><a class='page-link' href='?page={$i}'>{$i}</a></li>";
        }
        
        // 次のページへのリンク
        if ($currentPage < $totalPages) {
            $nextPage = $currentPage + 1;
            $html .= "<li class='page-item'><a class='page-link' href='?page={$nextPage}'>&raquo;</a></li>";
        }
        
        $html .= '</ul>';
        return $html;
    }
}
