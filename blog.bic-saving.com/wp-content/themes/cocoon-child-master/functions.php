<?php //子テーマ用関数
if ( !defined( 'ABSPATH' ) ) exit;

//子テーマ用のビジュアルエディタースタイルを適用
add_editor_style();

//以下に子テーマ用の関数を書く
//

@ini_set( 'upload_max_filesize' , '32M' );
@ini_set( 'post_max_size', '32M');
@ini_set( 'memory_limit', '256M' ); // メモリ上限も増やしておくと確実
