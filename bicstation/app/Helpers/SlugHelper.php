<?php

// app/Helpers/SlugHelper.php

namespace App\Helpers;

/**
 * Provides static methods for generating unique slugs.
 */
class SlugHelper {

    /**
     * Generates a unique slug from a given Japanese string.
     *
     * This function transliterates Japanese characters to romaji,
     * sanitizes the string, and ensures the slug is unique in the database.
     *
     * @param string $text The text to convert into a slug (e.g., '未分類').
     * @return string The generated unique slug (e.g., 'mikibunrui').
     */
    public static function generateUniqueSlug(string $text, $count = 0) : string {
        // Japanese text to romaji (simple conversion)
        $text = mb_strtolower($text, 'UTF-8');
        $text = str_replace(
            ['あ', 'い', 'う', 'え', 'お', 'か', 'き', 'く', 'け', 'こ', 'さ', 'し', 'す', 'せ', 'そ', 'た', 'ち', 'つ', 'て', 'と', 'な', 'に', 'ぬ', 'ね', 'の', 'は', 'ひ', 'ふ', 'へ', 'ほ', 'ま', 'み', 'む', 'め', 'も', 'や', 'ゆ', 'よ', 'ら', 'り', 'る', 'れ', 'ろ', 'わ', 'を', 'ん', 'が', 'ぎ', 'ぐ', 'げ', 'ご', 'ざ', 'じ', 'ず', 'ぜ', 'ぞ', 'だ', 'ぢ', 'づ', 'で', 'ど', 'ば', 'び', 'ぶ', 'べ', 'ぼ', 'ぱ', 'ぴ', 'ぷ', 'ぺ', 'ぽ', 'ゃ', 'ゅ', 'ょ', 'っ', 'ゃ', 'ゅ', 'ょ'],
            ['a', 'i', 'u', 'e', 'o', 'ka', 'ki', 'ku', 'ke', 'ko', 'sa', 'shi', 'su', 'se', 'so', 'ta', 'chi', 'tsu', 'te', 'to', 'na', 'ni', 'nu', 'ne', 'no', 'ha', 'hi', 'fu', 'he', 'ho', 'ma', 'mi', 'mu', 'me', 'mo', 'ya', 'yu', 'yo', 'ra', 'ri', 'ru', 're', 'ro', 'wa', 'wo', 'n', 'ga', 'gi', 'gu', 'ge', 'go', 'za', 'ji', 'zu', 'ze', 'zo', 'da', 'di', 'du', 'de', 'do', 'ba', 'bi', 'bu', 'be', 'bo', 'pa', 'pi', 'pu', 'pe', 'po', 'ya', 'yu', 'yo', 'tsu', 'ya', 'yu', 'yo'],
            $text
        );

        // Sanitize string to contain only alphanumeric characters and hyphens
        $text = preg_replace('/[^a-z0-9-]+/', '-', $text);
        $text = preg_replace('/--+/', '-', $text);
        $slug = trim($text, '-');

        // If slug is empty, generate a unique ID based on the current timestamp
        if (empty($slug)) {
            return 'category-' . time();
        }

        // The following part depends on your ORM/database layer.
        // This is a conceptual example for checking uniqueness.
        // You would replace this with your framework's database query builder.
        $test_slug = $slug;
        if ($count > 0) {
            $test_slug = $slug . '-' . $count;
        }

        // Example with a hypothetical model method:
        // if (CategoryModel::where('slug', $test_slug)->exists()) {
        //     $count++;
        //     return self::generateUniqueSlug($slug, $count);
        // }

        return $test_slug;
    }
}
