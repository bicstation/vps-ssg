<?php
// public_html/app/Controllers/AdminProductsController.php

namespace App\Controllers;

use App\Models\Product;

/**
 * 管理者向けの商品CRUDコントローラ
 */
class AdminProductsController extends Controller
{
    /**
     * 商品管理一覧ページを表示する (Read)
     */
    public function index()
    {
        $products = Product::getAllProducts();

        $data = [
            'title' => '商品管理',
            'page_heading' => 'Manage Products',
            'products' => $products
        ];

        $this->render('admin/products/index', $data);
    }

    /**
     * 単一商品の詳細ページを表示する (Read)
     */
    public function show()
    {
        $id = filter_input(INPUT_GET, 'id', FILTER_VALIDATE_INT);

        if ($id === false || $id === null) {
            header('Location: /admin/products');
            exit;
        }

        $product = Product::getProductById($id);

        if ($product === null) {
            header('Location: /admin/products');
            exit;
        }

        $data = [
            'title' => htmlspecialchars($product['name']) . ' - 詳細',
            'page_heading' => htmlspecialchars($product['name']),
            'product' => $product
        ];

        $this->render('admin/products/show', $data);
    }

    /**
     * 商品作成フォームを表示する (Create)
     */
    public function create()
    {
        $data = [
            'title' => '商品追加',
            'page_heading' => 'Add a New Product'
        ];

        $this->render('admin/products/create', $data);
    }

    /**
     * 新しい商品をデータベースに保存する (Create)
     */
    public function store()
    {
        $name = $_POST['name'] ?? null;
        $price = $_POST['price'] ?? null;
        $description = $_POST['description'] ?? null;

        if ($name && $price && $description) {
            $newProduct = [
                'name' => $name,
                'price' => (int)$price,
                'description' => $description
            ];

            Product::addProduct($newProduct);
            header('Location: /admin/products');
            exit;
        } else {
            $this->render('admin/products/create', ['error' => 'すべてのフィールドを入力してください。']);
        }
    }

    /**
     * 商品編集フォームを表示する (Update)
     */
    public function edit()
    {
        $id = filter_input(INPUT_GET, 'id', FILTER_VALIDATE_INT);

        if ($id === false || $id === null) {
            header('Location: /admin/products');
            exit;
        }

        $product = Product::getProductById($id);

        if ($product === null) {
            header('Location: /admin/products');
            exit;
        }

        $data = [
            'title' => '商品編集',
            'page_heading' => 'Edit Product',
            'product' => $product
        ];

        $this->render('admin/products/edit', $data);
    }

    /**
     * 既存の商品をデータベースで更新する (Update)
     */
    public function update()
    {
        // POSTされたデータから各フィールドの値を取得する
        // `?? null`や`?? ''`を使うことで、データがない場合でもエラーにならないようにする
        $id = filter_input(INPUT_POST, 'id', FILTER_VALIDATE_INT);
        $name = $_POST['name'] ?? null;
        $price = $_POST['price'] ?? null;
        $description = $_POST['description'] ?? null;

        // 追加されたフィールドも$_POSTから取得する
        $image_url = $_POST['image_url'] ?? null;
        $affiliate_link = $_POST['affiliate_link'] ?? null;
        $cpu = $_POST['cpu'] ?? null;
        $ram = $_POST['ram'] ?? null;
        $storage = $_POST['storage'] ?? null;
        $gpu = $_POST['gpu'] ?? null;
        $category = $_POST['category'] ?? null;

        // 必須フィールド（id, name, price, description）がすべて揃っているかチェック
        if ($id && $name && $price && $description) {
            // 更新するデータを連想配列にまとめる
            $updatedProduct = [
                'name' => $name,
                'price' => (int)$price,
                'description' => $description,
                // ここに新しいフィールドを追加する
                'image_url' => $image_url,
                'affiliate_link' => $affiliate_link,
                'cpu' => $cpu,
                'ram' => $ram,
                'storage' => $storage,
                'gpu' => $gpu,
                'category' => $category,
            ];

            // Productモデルの更新メソッドを呼び出し
            Product::updateProduct($id, $updatedProduct);

            // 更新完了後、詳細ページにリダイレクト
            header('Location: /admin/products/show?id=' . $id);
            exit;
        } else {
            // 必須フィールドが不足している場合は編集ページにリダイレクト
            header('Location: /admin/products/edit?id=' . $id);
            exit;
        }
    }

    /**
     * 商品をデータベースから削除する (Delete)
     */
    public function destroy()
    {
        $id = filter_input(INPUT_POST, 'id', FILTER_VALIDATE_INT);

        if ($id) {
            Product::deleteProduct($id);
        }

        header('Location: /admin/products');
        exit;
    }
}
