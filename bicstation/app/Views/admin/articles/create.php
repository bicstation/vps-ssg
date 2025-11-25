<?php
// app/Views/admin/articles/create.php
?>

<div class="container mt-5">
    <h1 class="mb-4">新規記事作成</h1>

    <?php 
    $formAction = '/admin/articles/store';
    $buttonText = '作成';
    $article = ['title' => '', 'body' => ''];
    require_once '_form.php';
    ?>
</div>
