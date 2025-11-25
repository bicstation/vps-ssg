<?php
// アプリケーション全体の設定ファイル
// 例: define('SITE_NAME', 'ビックステーションPCアフィリエイト');

return [
    'app' => [
        // デバッグモードのON/OFF
        // trueに設定すると詳細なエラーが表示され、開発に役立ちます。
        // 本番環境では必ずfalseに設定してください。
        'debug_mode' => true,
    ],
    'database' => [
        'host' => 'localhost',
        'name' => 'wp552476_bicstation',
        'user' => 'wp552476_pc',
        'pass' => '1492nabe',
        'options' => [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
            PDO::ATTR_EMULATE_PREPARES => false,
            PDO::MYSQL_ATTR_INIT_COMMAND => 'SET NAMES utf8mb4'
        ]
    ]
];