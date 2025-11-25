<?php

namespace Core;

/**
 * シンプルなルーティングクラス
 */
class Router
{
    protected $routes = [];

    /**
     * ルートを追加する
     * @param string $uri マッチさせるURIパターン
     * @param array $callback コントローラーとアクションの配列 ['ControllerName', 'actionMethod']
     * @param string $method HTTPメソッド (GET, POSTなど)
     */
    public function addRoute($uri, $callback, $method)
    {
        // trim関数でURIの先頭と末尾のスラッシュを削除
        $uri = trim($uri, '/');
        if (empty($uri)) {
            $uri = '/';
        }
        // ルートをHTTPメソッドごとに配列に格納
        $this->routes[strtoupper($method)][$uri] = $callback;
    }

    /**
     * リクエストをディスパッチ（振り分け）する
     */
    public function dispatch()
    {
        // リクエストURIを取得し、先頭と末尾のスラッシュを削除
        $uri = trim(parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH), '/');
        if (empty($uri)) {
            $uri = '/';
        }
        
        $requestMethod = strtoupper($_SERVER['REQUEST_METHOD']);

        error_log("Debug (Router::dispatch): Attempting to dispatch URI: '{$uri}' with Method: '{$requestMethod}'");

        // 固定URIでルートが存在するか最初にチェック
        if (isset($this->routes[$requestMethod][$uri])) {
            $callback = $this->routes[$requestMethod][$uri];
            $this->callControllerAction($callback);
            return;
        }

        // 固定URIでマッチしない場合、動的URI（正規表現）でルートを検索
        if (isset($this->routes[$requestMethod])) {
            foreach ($this->routes[$requestMethod] as $routePattern => $callback) {
                // URIパターンを正規表現としてマッチング
                if (preg_match("#^" . $routePattern . "$#", $uri, $matches)) {
                    // 正規表現の最初のマッチ（完全なURI）を除外
                    array_shift($matches);
                    
                    // コントローラーのアクションを実行
                    $this->callControllerAction($callback, $matches);
                    return;
                }
            }
        }

        // マッチするルートがない場合
        $this->notFound("No route found for URI: {$uri} with Method: {$requestMethod}");
        error_log("Error (Router::dispatch): No route found for URI: '{$uri}' with Method: '{$requestMethod}'");
    }

    /**
     * コントローラーのアクションを呼び出す
     * @param array $callback コントローラーとアクション
     * @param array $params URIから抽出されたパラメータ
     */
    protected function callControllerAction(array $callback, array $params = [])
    {
        $controllerClass = $callback[0];
        $actionMethod = $callback[1];
    
        if (class_exists($controllerClass)) {
            $controller = new $controllerClass();
            if (method_exists($controller, $actionMethod)) {
                error_log("Debug (Router::dispatch): Dispatching to: " . $controllerClass . "::" . $actionMethod);
                // パラメータをアクションメソッドに渡して実行
                call_user_func_array([$controller, $actionMethod], $params);
            } else {
                $this->notFound("Method '{$actionMethod}' not found in controller '{$controllerClass}'.");
                error_log("Error (Router::dispatch): Method not found: '{$actionMethod}' in '{$controllerClass}'.");
            }
        } else {
            $this->notFound("Controller '{$controllerClass}' not found.");
            error_log("Error (Router::dispatch): Controller not found: '{$controllerClass}'.");
        }
    }

    /**
     * 404エラーページを表示する
     * @param string $message エラーメッセージ
     */
    protected function notFound($message = "The page you requested could not be found.")
    {
        header("HTTP/1.0 404 Not Found");
        error_log("Error (Router::notFound): 404 Not Found - " . $message);
        echo "<h1>404 Not Found</h1>";
        echo "<p>{$message}</p>";
    }
}
