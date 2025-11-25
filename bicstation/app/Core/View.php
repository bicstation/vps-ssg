<?php
// public_html/app/Core/View.php
namespace Core;

/**
 * ビューとレイアウトをレンダリングするクラス
 */
class View
{
    /**
     * @var string ビューファイル名
     */
    protected $viewName;

    /**
     * @var string レイアウトファイル名
     */
    protected $layoutName;

    /**
     * @var array ビューに渡すデータ
     */
    protected $data = [];

    /**
     * コンストラクタ
     *
     * @param string $viewName レンダリングするビューファイル名 (例: 'home/index')
     * @param string $layoutName 使用するレイアウトファイル名 (例: 'default')
     */
    public function __construct($viewName, $layoutName = 'default')
    {
        $this->viewName = $viewName;
        $this->layoutName = $layoutName;
    }

    /**
     * ビューにデータを割り当てる
     *
     * @param string $key データのキー
     * @param mixed $value データの値
     */
    public function assign($key, $value)
    {
        $this->data[$key] = $value;
    }

    /**
     * ビューとレイアウトをレンダリングして出力する
     */
    public function render()
    {
        // データの変数を展開
        extract($this->data);

        // ビューファイルのパスを生成
        $viewPath = __DIR__ . "/../Views/{$this->viewName}.php";
        
        // レイアウトファイルのパスを生成
        $layoutPath = __DIR__ . "/../Views/layouts/{$this->layoutName}.php";
        
        // ビューファイルが存在するか確認
        if (!file_exists($viewPath)) {
            throw new \Exception("View file not found: {$viewPath}");
        }

        // レイアウトファイルが存在するか確認
        if (!file_exists($layoutPath)) {
            throw new \Exception("Layout file not found: {$layoutPath}");
        }

        // バッファリングを開始
        ob_start();

        // ビューファイルをインクルード（ここでビューの内容がバッファに書き込まれる）
        require $viewPath;

        // ビューの内容を変数に格納
        $content = ob_get_clean();

        // レイアウトファイルをインクルード（ここで最終的なHTMLが出力される）
        require $layoutPath;
    }
}