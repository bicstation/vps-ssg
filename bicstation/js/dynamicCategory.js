/**
 * 動的なカテゴリ選択プルダウンを設定します。
 * @param {HTMLElement} parentSelect - 親カテゴリのセレクト要素。
 * @param {HTMLElement} childSelect - 子カテゴリのセレクト要素。
 * @param {string} initialChildValue - 初期選択される子カテゴリの値。
 */
function setupDynamicCategorySelect(parentSelect, childSelect, initialChildValue) {
    // 子カテゴリのオプションをキャッシュ
    const allChildOptions = Array.from(childSelect.options).filter(option => option.dataset.parentId);
    
    // フィルタリング関数
    const filterChildCategories = () => {
        const selectedParentId = parentSelect.value;
        
        // 全ての子カテゴリを非表示に
        allChildOptions.forEach(option => {
            option.style.display = 'none';
        });
        
        // 親カテゴリに紐づく子カテゴリのみを表示
        allChildOptions.forEach(option => {
            if (option.dataset.parentId === selectedParentId) {
                option.style.display = '';
            }
        });

        // 親カテゴリが変更されたら子カテゴリの選択を解除
        // activeElementでユーザーの操作による変更か判別
        if (document.activeElement !== childSelect) {
            childSelect.value = '';
        }
    };

    // 親カテゴリの変更イベントをリッスン
    parentSelect.addEventListener('change', filterChildCategories);
    
    // 初期状態をセットアップ
    const initialSetup = () => {
        const initialParentId = parentSelect.value;
        // 親が選択されていれば子をフィルタリング
        if (initialParentId) {
            filterChildCategories();
            // ページロード時に子カテゴリが設定されていれば、それを選択
            if (initialChildValue) {
                const foundChild = allChildOptions.find(opt => opt.value === initialChildValue);
                if (foundChild && foundChild.dataset.parentId === initialParentId) {
                    childSelect.value = initialChildValue;
                }
            }
        } else {
             // 親が未選択なら全ての子カテゴリを非表示に
             allChildOptions.forEach(option => option.style.display = 'none');
        }
    };
    initialSetup();
}

document.addEventListener('DOMContentLoaded', function() {
    const parentSelect = document.getElementById('parent_category');
    const childSelect = document.getElementById('category_id');

    // HTMLで定義された初期値を参照
    const initialChildValue = window.initialChildValue;

    // カテゴリ選択プルダウンのセットアップ
    if (parentSelect && childSelect) {
        setupDynamicCategorySelect(parentSelect, childSelect, initialChildValue);
    }

    const newCategoryFormBtn = document.getElementById('show-new-category-form-btn');
    const newCategoryForm = document.getElementById('new-category-form');
    const newCategoryMessage = document.getElementById('new-category-message');
    const newCategoryFormInner = document.getElementById('new-category-form-inner');
    const updateBannerButton = document.getElementById('update-banner-button');
    const confirmUpdateButton = document.getElementById('confirm-update-button');
    const editBannerForm = document.getElementById('edit-banner-form');
    const messagesContainer = document.getElementById('messages-container');
    
    // モーダルインスタンスの取得
    const confirmationModalElement = document.getElementById('confirmationModal');
    const loadingModalElement = document.getElementById('loadingModal');
    const confirmationModal = new bootstrap.Modal(confirmationModalElement);
    const loadingModal = new bootstrap.Modal(loadingModalElement);

    // 「新しいカテゴリを追加」ボタンのイベント
    if (newCategoryFormBtn) {
        newCategoryFormBtn.addEventListener('click', function() {
            newCategoryForm.style.display = (newCategoryForm.style.display === 'none') ? 'block' : 'none';
            newCategoryMessage.style.display = 'none';
        });
    }

    // 新規カテゴリ登録フォームの送信イベント（非同期）
    if (newCategoryFormInner) {
        newCategoryFormInner.addEventListener('submit', function(e) {
            e.preventDefault();
            const newCategoryName = document.getElementById('new_category_name').value;
            if (newCategoryName.trim() === '') {
                newCategoryMessage.className = 'alert alert-danger';
                newCategoryMessage.textContent = 'カテゴリ名を入力してください。';
                newCategoryMessage.style.display = 'block';
                return;
            }

            const formData = new FormData(newCategoryFormInner);

            fetch('/admin/categories/create', {
                    method: 'POST',
                    body: formData
                })
                .then(response => {
                    if (!response.ok) {
                        throw new Error(`HTTP error! status: ${response.status}`);
                    }
                    return response.json();
                })
                .then(data => {
                    if (data.status === 'success') {
                        newCategoryMessage.className = 'alert alert-success';
                        newCategoryMessage.textContent = 'カテゴリが正常に登録されました。';
                        
                        if (data.new_category) {
                            const newOption = document.createElement('option');
                            newOption.value = data.new_category.id;
                            newOption.textContent = data.new_category.name;
                            
                            const newCategoryParentSelect = document.getElementById('new_category_parent');

                            // 新規追加されたカテゴリを既存のプルダウンに追加
                            if (data.new_category.parent_id === null || data.new_category.parent_id == 0) {
                                parentSelect.appendChild(newOption.cloneNode(true));
                                newCategoryParentSelect.appendChild(newOption);
                            } else {
                                newOption.dataset.parentId = data.new_category.parent_id;
                                childSelect.appendChild(newOption);
                            }
                            
                            // プルダウンを再初期化して最新の状態を反映
                            // window.initialChildValueは更新されないので、nullを渡して再描画
                            setupDynamicCategorySelect(parentSelect, childSelect, null);
                        }
                    } else {
                        newCategoryMessage.className = 'alert alert-danger';
                        newCategoryMessage.textContent = data.message || 'カテゴリ登録に失敗しました。';
                    }
                    newCategoryMessage.style.display = 'block';
                    newCategoryFormInner.reset();
                })
                .catch(error => {
                    console.error('Error:', error);
                    newCategoryMessage.className = 'alert alert-danger';
                    newCategoryMessage.textContent = `通信中にエラーが発生しました: ${error.message}`;
                    newCategoryMessage.style.display = 'block';
                });
        });
    }

    // 更新ボタンのクリックイベント
    if (updateBannerButton) {
        updateBannerButton.addEventListener('click', function() {
            if (editBannerForm.checkValidity()) {
                confirmationModal.show();
            } else {
                editBannerForm.reportValidity();
            }
        });
    }

    // モーダル内の更新ボタンのクリックイベント（非同期通信）
    if (confirmUpdateButton && editBannerForm) {
        confirmUpdateButton.addEventListener('click', async function() {
            confirmationModal.hide();
            loadingModal.show();
            messagesContainer.innerHTML = '';

            const formData = new FormData();
            formData.append('name', document.getElementById('name').value);
            formData.append('image_url', document.getElementById('image_url').value);
            formData.append('link_url', document.getElementById('link_url').value);
            formData.append('description', document.getElementById('description').value);
            formData.append('category_id', document.getElementById('category_id').value);
            formData.append('reward', document.getElementById('reward').value);
            formData.append('epc', document.getElementById('epc').value);

            const bannerId = editBannerForm.action.split('/').pop();
            formData.append('id', bannerId);
            
            try {
                const response = await fetch(editBannerForm.action, {
                    method: 'POST',
                    body: formData
                });

                const result = await response.json();

                if (!response.ok) {
                    throw new Error(result.message || '更新に失敗しました。');
                }

                messagesContainer.innerHTML = `
                    <div class="alert alert-success alert-dismissible fade show" role="alert">
                        <i class="fas fa-check-circle me-2"></i><strong>成功！</strong> ${result.message || 'バナー情報が正常に更新されました。'}
                        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
                    </div>
                `;
            } catch (error) {
                console.error('更新エラー:', error);
                messagesContainer.innerHTML = `
                    <div class="alert alert-danger alert-dismissible fade show" role="alert">
                        <i class="fas fa-exclamation-triangle me-2"></i><strong>エラー！</strong> ${error.message}
                        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
                    </div>
                `;
            } finally {
                loadingModal.hide();
            }
        });
    }
});
