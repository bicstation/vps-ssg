<?php
// データベース接続設定ファイル

return [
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