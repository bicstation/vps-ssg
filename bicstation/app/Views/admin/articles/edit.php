<?php
// app/Views/admin/articles/edit.php
?>

<div class="container mt-5">
    <h1 class="mb-4">記事編集</h1>

    <?php 
    $formAction = '/admin/articles/update/' . $article['id'];
    $buttonText = '更新';
    require_once '_form.php';
    ?>
</div>