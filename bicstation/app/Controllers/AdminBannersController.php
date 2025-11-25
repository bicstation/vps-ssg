<?php
// app/Controllers/AdminBannersController.php
namespace App\Controllers;

use App\Models\Banner;
use App\Models\Category;
use Core\Request;
use Core\Response;
use Core\View;

class AdminBannersController extends Controller
{
    /**
     * バナー一覧表示 (Read)
     */
    public function index()
    {
        $this->checkAdmin();

        // BannerモデルのgetAllメソッドを呼び出し、全てのバナーデータを取得
        $banners = Banner::getAll();

        // ビューにデータを渡してレンダリング
        $this->render('admin/banners/index', ['banners' => $banners]);
    }

    /**
     * バナー作成フォーム表示 (Create)
     */
    public function create()
    {
        $this->checkAdmin();

        // Categoryモデルのインスタンスを作成し、all()メソッドでカテゴリデータを取得
        $categoryModel = new Category();
        $categories = $categoryModel->all();

        $this->render('admin/banners/create', ['categories' => $categories]);
    }

    /**
     * バナー作成処理 (Create)
     */
    public function store()
    {
        $this->checkAdmin();

        // POSTされたデータを取得
        $data = $_POST;

        // データのバリデーション（ここでは簡単な例）
        if (empty($data['name']) || empty($data['link_url'])) {
            // エラーがあればフォームに戻る
            $this->render('admin/banners/create', ['errors' => ['name' => 'バナー名とリンクURLは必須です。']]);
            return;
        }

        // category_idが送信されているか確認し、データに追加
        $data['category_id'] = $data['category_id'] ?? null;

        // バナーをデータベースに保存
        Banner::create($data);

        // バナー一覧ページにリダイレクト
        Response::redirect('/admin/banners');
    }

    /**
     * バナー編集フォーム表示 (Update)
     * @param int $id バナーID
     */
    public function edit(int $id)
    {
        $this->checkAdmin();

        // IDに紐づくバナーデータを取得
        $banner = Banner::getById($id);
        if (!$banner) {
            // バナーが見つからない場合、404エラーを表示
            Response::notFound();
        }

        // Categoryモデルのインスタンスを作成し、all()メソッドでカテゴリデータを取得
        $categoryModel = new Category();
        $categories = $categoryModel->all();

        // 編集フォームを表示し、バナーデータとカテゴリデータを渡す
        $this->render('admin/banners/edit', ['banner' => $banner, 'categories' => $categories]);
    }

    /**
     * バナー更新処理 (Update)
     * @param int $id バナーID
     */
    public function update(int $id)
    {
        $this->checkAdmin();

        // POSTされたデータを取得
        $data = $_POST;

        // データのバリデーション
        if (empty($data['name']) || empty($data['link_url'])) {
            Response::json(['status' => 'error', 'message' => 'バナー名とリンクURLは必須です。'], 400);
            return;
        }

        // 画像ファイルアップロードの処理
        if (isset($_FILES['image_file']) && $_FILES['image_file']['error'] === UPLOAD_ERR_OK) {
            $uploadDir = 'uploads/banners/'; // 適切なアップロードディレクトリを設定してください
            $fileTmpPath = $_FILES['image_file']['tmp_name'];
            $fileName = $_FILES['image_file']['name'];
            $fileExtension = pathinfo($fileName, PATHINFO_EXTENSION);
            $newFileName = md5(time() . $fileName) . '.' . $fileExtension;
            $destPath = $uploadDir . $newFileName;

            // アップロードディレクトリが存在しない場合は作成
            if (!is_dir($uploadDir)) {
                mkdir($uploadDir, 0777, true);
            }

            // ファイルを保存
            if (move_uploaded_file($fileTmpPath, $destPath)) {
                // ファイルの相対パスをデータベースに保存するため、データ配列に追加
                $data['image_url'] = '/' . $destPath;
            } else {
                Response::json(['status' => 'error', 'message' => 'ファイルのアップロードに失敗しました。'], 500);
                return;
            }
        } else {
            // 新しいファイルがアップロードされていない場合は、既存のimage_urlを使用
            // $_POST['image_url']がFormDataから送信されていることを確認
            if (isset($data['image_url'])) {
                $data['image_url'] = $data['image_url'];
            } else {
                // または、データベースから既存のバナー情報を取得してimage_urlを使用
                // 例: $existingBanner = Banner::find($id);
                // $data['image_url'] = $existingBanner['image_url'];
            }
        }

        // category_idが送信されているか確認し、データに追加
        $data['category_id'] = $data['category_id'] ?? null;
        $data['reward'] = $data['reward'] ?? null;
        $data['epc'] = $data['epc'] ?? null;

        // バナーを更新
        Banner::update($id, $data);

        // バナー更新成功後、JSON形式で成功メッセージを返す
        Response::json(['status' => 'success', 'message' => 'バナー情報が正常に更新されました。']);
    }

    /**
     * バナー削除処理 (Delete)
     * @param int $id バナーID
     */
    public function destroy(int $id)
    {
        $this->checkAdmin();

        // バナーを削除
        Banner::delete($id);

        // バナー一覧ページにリダイレクト
        Response::redirect('/admin/banners');
    }

    /**
     * 管理者権限をチェックするプライベートメソッド
     */
    private function checkAdmin()
    {
        // セッションからユーザー情報を取得
        if (!isset($_SESSION['user_id'])) {
            // ログインしていない場合、ログインページにリダイレクト
            Response::redirect('/login');
        }

        // ログインしているユーザーが管理者かどうかをチェック
        // ここではuser_roleが'admin'であると仮定
        if (!isset($_SESSION['user_role']) || $_SESSION['user_role'] !== 'admin') {
            // 管理者でない場合、一般ユーザーダッシュボードにリダイレクト
            Response::redirect('/dashboard');
        }
    }
}
