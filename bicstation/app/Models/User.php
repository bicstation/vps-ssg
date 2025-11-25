<?php
// public_html/app/Models/User.php

namespace App\Models;

use PDO;
use PDOException;
use Core\Database; // Databaseクラスのuseを追加

/**
 * ユーザー情報を扱うモデル
 */
class User extends Model
{
    protected static $table = 'users'; // 紐づくテーブル名

    /**
     * 新しいユーザーを登録する
     * パスワードは必ずここでハッシュ化する
     * @param array $data ユーザーデータ (例: ['username' => '...', 'email' => '...', 'passwordRaw' => '...', 'role' => '...'])
     * @return int 影響を受けた行数 (通常は1)
     */
    public static function create(array $data): int
    {
        // パスワードのハッシュ化 (セキュリティ上必須)
        $hashedPassword = password_hash($data['passwordRaw'], PASSWORD_DEFAULT);

        $sql = "INSERT INTO " . self::$table . " (username, email, password, role) VALUES (:username, :email, :password, :role)";
        $params = [
            ':username' => $data['username'],
            ':email' => $data['email'],
            ':password' => $hashedPassword,
            ':role' => $data['role']
        ];
        return self::execute($sql, $params);
    }

    /**
     * 指定された識別子（ユーザー名またはメールアドレス）でユーザーを検索します。
     * ログイン時に使用されます。
     *
     * @param string $identifier ユーザー名またはメールアドレス
     * @return array|null ユーザーデータ配列、または見つからない場合はnull
     */
    public static function findUserByIdentifier(string $identifier): ?array
    {
        $sql = "SELECT * FROM " . self::$table . " WHERE username = :username_val OR email = :email_val LIMIT 1";
        $params = [
            ':username_val' => $identifier,
            ':email_val' => $identifier
        ];
        $result = self::query($sql, $params);
        return $result[0] ?? null;
    }

    /**
     * IDでユーザーを更新する
     * @param int $id
     * @param array $data 更新データ (例: ['username' => 'new_name', 'email' => 'new_email@example.com'])
     * @return int 影響を受けた行数
     */
    public static function update(int $id, array $data): int
    {
        $setSql = [];
        $params = [':id' => $id];

        if (isset($data['username'])) {
            $setSql[] = "username = :username";
            $params[':username'] = $data['username'];
        }
        if (isset($data['email'])) {
            $setSql[] = "email = :email";
            $params[':email'] = $data['email'];
        }
        // パスワードが指定され、空でない場合のみハッシュ化して更新
        if (isset($data['password']) && !empty($data['password'])) {
            $setSql[] = "password = :password";
            $params[':password'] = password_hash($data['password'], PASSWORD_DEFAULT);
        }
        if (isset($data['role'])) {
            $setSql[] = "role = :role";
            $params[':role'] = $data['role'];
        }

        if (empty($setSql)) {
            return 0; // 更新するデータがない
        }

        $sql = "UPDATE " . self::$table . " SET " . implode(', ', $setSql) . " WHERE id = :id";
        return self::execute($sql, $params);
    }

    /**
     * IDでユーザーを削除する
     * @param int $id
     * @return int 影響を受けた行数
     */
    public static function delete(int $id): int
    {
        $sql = "DELETE FROM " . self::$table . " WHERE id = :id";
        $params = [':id' => $id];
        return self::execute($sql, $params);
    }

    /**
     * IDでユーザーを取得する
     * @param int $id
     * @return array|null ユーザーデータ、見つからない場合はnull
     */
    public static function findById(int $id): ?array
    {
        $sql = "SELECT * FROM " . self::$table . " WHERE id = :id LIMIT 1";
        $params = [':id' => $id];
        $result = self::query($sql, $params);
        return $result[0] ?? null;
    }

    /**
     * 全てのユーザーを取得する
     * @return array ユーザーデータの配列
     */
    public static function getAll(): array
    {
        $sql = "SELECT * FROM " . self::$table . " ORDER BY id DESC";
        return self::query($sql);
    }

    /**
     * ユーザー名でユーザーを取得する
     * 主にユーザー登録時のユーザー名重複チェックに使用
     * @param string $username
     * @return array|null ユーザーデータ、見つからない場合はnull
     */
    public static function findByUsername(string $username): ?array
    {
        $sql = "SELECT * FROM " . self::$table . " WHERE username = :username LIMIT 1";
        $params = [':username' => $username];
        $result = self::query($sql, $params);
        return $result[0] ?? null;
    }

    /**
     * パスワードを検証する
     * @param string $passwordRaw (ハッシュ化前の生パスワード)
     * @param string $hashedPassword (データベースから取得したハッシュ化されたパスワード)
     * @return bool パスワードが一致すればtrue、そうでなければfalse
     */
    public static function verifyPassword(string $passwordRaw, string $hashedPassword): bool
    {
        return password_verify($passwordRaw, $hashedPassword);
    }
    
    /**
     * メールアドレスでユーザーを取得する
     * @param string $email
     * @return array|null ユーザーデータ、見つからない場合はnull
     */
    public static function findByEmail(string $email): ?array
    {
        $sql = "SELECT * FROM " . self::$table . " WHERE email = :email LIMIT 1";
        $params = [':email' => $email];
        $result = self::query($sql, $params);
        return $result[0] ?? null;
    }
}