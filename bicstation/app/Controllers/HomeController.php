<?php
// public_html/app/Controllers/HomeController.php

namespace App\Controllers;

// 基底コントローラーを継承
class HomeController extends Controller
{
    public function index()
    {
        // ビューに渡すデータ (今回はタイトルのみ)
        $data = [
            'title' => 'トップページ - ビックステーションPCアフィリエイト',
            'page_heading' => 'Welcome to our PC Affiliate Site!',
            'page_message' => 'これは自作MVCフレームワークで構築されたパソコンアフィリエイトサイトのトップページです。'
        ];
        // 'home/index' ビューをレンダリング
        $this->render('home/index', $data);
    }
}