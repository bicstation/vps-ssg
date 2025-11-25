<?php
// public_html/app/Controllers/ProductsController.php

namespace App\Controllers;

use App\Models\Product;

/**
 * 一般ユーザー向けの商品閲覧コントローラ
 */
class ProductsController extends Controller
{
    /**
     * 商品一覧ページを表示する
     */
    public function index()
    {
        $products = Product::getAllProducts();

        $data = [
            'title' => 'パソコン一覧',
            'page_heading' => 'PC Products List',
            'products' => $products
        ];
        
        $this->render('products/index', $data);
    }

    /**
     * 単一商品の詳細ページを表示する
     */
    public function show()
    {
        $id = filter_input(INPUT_GET, 'id', FILTER_VALIDATE_INT);

        if ($id === false || $id === null) {
            header('Location: /products');
            exit;
        }

        $product = Product::getProductById($id);

        if ($product === null) {
            header('Location: /products');
            exit;
        }

        $data = [
            'title' => htmlspecialchars($product['name']) . ' - 詳細',
            'page_heading' => htmlspecialchars($product['name']),
            'product' => $product
        ];
        
        $this->render('products/show', $data);
    }
}
