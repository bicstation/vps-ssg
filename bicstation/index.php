<?php

// ウェブサーバーからindex.phpにリクエストが到達したことを確認する
error_log("PHP script started! If you see this, .htaccess is routing correctly. Request URI: " . $_SERVER['REQUEST_URI']);
error_log("--- Initial \$_SERVER ---");
error_log(print_r($_SERVER, true));
error_log("-------------------------");

// // セッションを開始
// if (session_status() == PHP_SESSION_NONE) {
//     session_start();
// }

error_log("Debug (index.php): Initial Session State:");
error_log(print_r($_SESSION, false));

// Composerのオートローダーを読み込む
require_once __DIR__ . '/vendor/autoload.php';
error_log("Debug (index.php): Autoloader loaded.");

// アプリケーションのルートディレクトリを定義
define('APP_ROOT', __DIR__ . '/app/');

// ★★★ ここから変更 ★★★
// 設定ファイルを統合したconfig.phpを読み込む
$config = require_once __DIR__ . '/app/Config/config.php';
// ★★★ ここまで変更 ★★★

error_log("Debug (index.php): App configs loaded.");

// --- デバッグモードによるエラー表示設定の切り替え ---
// ★★★ ここから変更 ★★★
if ($config['app']['debug_mode'] === true) {
    ini_set('display_errors', 1);
    error_reporting(E_ALL);
    ini_set('log_errors', 1);
    ini_set('error_log', APP_ROOT . 'Storage/logs/php_errors.log');
} else {
    ini_set('display_errors', 0);
    error_reporting(E_ALL);
    ini_set('log_errors', 1);
    ini_set('error_log', APP_ROOT . 'Storage/logs/php_errors.log');
}
// ★★★ ここまで変更 ★★★

// ★★★ 修正箇所: useステートメントをファイルの先頭に近い位置に移動 ★★★
use App\Models\AccessLog;

// ★★★ アクセスログの記録処理をここに挿入 ★★★
// ルーティングの前にログを記録することで、すべてのリクエストを捕捉します。
try {
    $userId = $_SESSION['user_id'] ?? null; // セッションからユーザーIDを取得
    $logData = [
        'user_id' => $userId,
        'path' => $_SERVER['REQUEST_URI'],
        'ip_address' => $_SERVER['REMOTE_ADDR'],
        'user_agent' => $_SERVER['HTTP_USER_AGENT'] ?? null,
    ];

    AccessLog::create($logData);

} catch (\Exception $e) {
    // ログ記録に失敗しても、アプリケーションの動作は止めずにログに記録する
    error_log('Failed to log access: ' . $e->getMessage());
}
// ★★★ ログ記録処理ここまで ★★★

// ルーティング定義ファイルを読み込み、ルートを設定する関数を呼び出す
require_once APP_ROOT . 'Config/routes.php';

// ルーターを初期化
$router = new Core\Router();

// ルート定義関数を呼び出し、ルーターにルートを登録
defineRoutes($router);
error_log("Debug (index.php): Router initialized and routes defined.");

// ルートをディスパッチ
error_log("Debug (index.php): About to dispatch router. Current URI: " . $_SERVER['REQUEST_URI']);
$router->dispatch();
error_log("Debug (index.php): Router dispatched. (This line might not appear if redirected or rendered)");
