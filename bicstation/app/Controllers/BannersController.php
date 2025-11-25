<?php
// public_html/app/Controllers/BannersController.php

namespace App\Controllers;

use App\Models\Banner;

/**
 * 一般ユーザー向けの商品閲覧コントローラ
 */
class BannersController extends Controller
{
    /**
     * バナー一覧ページを表示する
     */
    public function index()
    {
        $banners = Banner::getAll();

        $data = [
            'title' => 'バナー一覧',
            'page_heading' => 'バナーリスト',
            'banners' => $banners // ここを 'banners' に修正
        ];
        
        $this->render('banners/index', $data);
    }

    /**
     * 単一バナーの詳細ページを表示する
     */
    public function show()
    {
        $id = filter_input(INPUT_GET, 'id', FILTER_VALIDATE_INT);

        if ($id === false || $id === null) {
            header('Location: /banners');
            exit;
        }

        $banner = Banner::getById($id);

        if ($banner === null) {
            header('Location: /banners');
            exit;
        }

        $data = [
            'title' => htmlspecialchars($banner['name']) . ' - 詳細',
            'page_heading' => htmlspecialchars($banner['name']),
            'banner' => $banner // ここを 'banner' に修正
        ];
        
        // ビューのパスを修正
        $this->render('banners/show', $data); 
    }
}