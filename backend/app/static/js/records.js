document.addEventListener('DOMContentLoaded', function() {
    // 启动时钟
    updateClock();
    setInterval(updateClock, 1000);

    // 检查登录状态
    checkLoginStatus();
    
    // 退出登录
    document.getElementById('logout-btn').addEventListener('click', function(e) {
        e.preventDefault();
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        window.location.href = '/login.html';
    });
    
    // 加载记录
    loadRecords();

    // 搜索表单提交
    const searchForm = document.getElementById('searchForm');
    if (searchForm) {
        searchForm.addEventListener('submit', function(e) {
            e.preventDefault();
            window.currentPage = 1;
            loadRecords();
        });
    }

    // 重置搜索
    const resetSearchBtn = document.getElementById('resetSearchBtn');
    if (resetSearchBtn) {
        resetSearchBtn.addEventListener('click', function() {
            document.getElementById('searchPlateNumber').value = '';
            document.getElementById('startDate').value = '';
            document.getElementById('endDate').value = '';
            document.getElementById('searchUsername').value = '';
            window.currentPage = 1;
            loadRecords();
        });
    }
    
    // 导出按钮点击事件
    document.getElementById('export-btn').addEventListener('click', function() {
        exportRecords();
    });
    
    // 保存复核结果
    document.getElementById('save-verify').addEventListener('click', function() {
        saveVerify();
    });

    // 修改密码
    const submitChangePassword = document.getElementById('submitChangePassword');
    if (submitChangePassword) {
        submitChangePassword.addEventListener('click', function() {
            const oldPassword = document.getElementById('oldPassword').value;
            const newPassword = document.getElementById('newPassword').value;
            const confirmPassword = document.getElementById('confirmPassword').value;

            if (!oldPassword || !newPassword || !confirmPassword) {
                alert('请填写所有字段');
                return;
            }

            if (newPassword !== confirmPassword) {
                alert('两次输入的新密码不一致');
                return;
            }

            if (newPassword.length < 3) {
                alert('新密码长度不能少于3位');
                return;
            }

            fetch('/api/auth/change-password', {
                method: 'PUT',
                headers: {
                    'Authorization': 'Bearer ' + localStorage.getItem('token'),
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    old_password: oldPassword,
                    new_password: newPassword
                })
            })
            .then(response => response.json())
            .then(data => {
                if (data.message === '密码修改成功') {
                    alert('密码修改成功，请重新登录');
                    localStorage.removeItem('token');
                    localStorage.removeItem('user');
                    window.location.href = '/login.html';
                } else {
                    alert(data.message || '修改失败');
                }
            })
            .catch(error => {
                console.error('Error:', error);
                alert('修改失败，请检查网络连接');
            });
        });
    }
});

function checkLoginStatus() {
    const token = localStorage.getItem('token');
    const user = localStorage.getItem('user');

    if (!token || !user) {
        window.location.href = '/login.html';
        return;
    }

    // 显示管理员链接
    const userObj = JSON.parse(user);
    if (userObj.role === 'admin') {
        document.getElementById('admin-link').style.display = 'block';
        // 管理员显示用户名搜索
        const usernameGroup = document.getElementById('usernameSearchGroup');
        if (usernameGroup) {
            usernameGroup.style.display = 'block';
        }
    }

    const welcomeText = document.getElementById('welcome-text');
    if (welcomeText) {
        welcomeText.style.color = '#FFD700';
        if (userObj.role === 'admin') {
            welcomeText.textContent = '你好，管理员';
        } else {
            welcomeText.textContent = `你好，${userObj.username}`;
        }
    }
}

function updateClock() {
    const clockText = document.getElementById('clock-text');
    if (clockText) {
        clockText.style.color = '#00FF00';
        const now = new Date();
        const year = now.getFullYear();
        const month = String(now.getMonth() + 1).padStart(2, '0');
        const day = String(now.getDate()).padStart(2, '0');
        const hours = String(now.getHours()).padStart(2, '0');
        const minutes = String(now.getMinutes()).padStart(2, '0');
        clockText.textContent = `当前时间为：${year}年${month}月${day}日${hours}时${minutes}分`;
    }
}

function loadRecords() {
    // 获取搜索条件
    const plateNumber = document.getElementById('searchPlateNumber')?.value || '';
    const startDate = document.getElementById('startDate')?.value || '';
    const endDate = document.getElementById('endDate')?.value || '';
    const username = document.getElementById('searchUsername')?.value || '';

    // 获取当前页码
    const currentPage = window.currentPage || 1;

    // 构建查询参数
    const params = new URLSearchParams();
    if (plateNumber) params.append('plate_number', plateNumber);
    if (startDate) params.append('start_date', startDate);
    if (endDate) params.append('end_date', endDate);
    if (username) params.append('username', username);
    params.append('page', currentPage);
    params.append('per_page', 15);

    const url = `/api/recognition/records?${params.toString()}`;

    fetch(url, {
        headers: {
            'Authorization': 'Bearer ' + localStorage.getItem('token')
        }
    })
    .then(response => response.json())
    .then(data => {
        const recordsBody = document.getElementById('records-body');
        recordsBody.innerHTML = '';

        const records = data.records || [];

        records.forEach(record => {
            const filename = record.image_path.split('/').pop();

            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${record.username}</td>
                <td>
                    <div style="text-align: center;">
                        <img src="/${record.image_path}" alt="${filename}" style="width: 100px; height: auto; cursor: pointer;" class="plate-image" data-image="/${record.image_path}">
                        <div style="font-size: 12px; margin-top: 5px; word-break: break-all;">${filename}</div>
                    </div>
                </td>
                <td>${record.plate_number}</td>
                <td>${(record.confidence * 100).toFixed(2)}%</td>
                <td>${record.is_verified ? '<span class="text-success">已复核</span>' : '<span class="text-warning">未复核</span>'}</td>
                <td>
                    ${!record.is_verified ? `<button class="btn btn-sm btn-primary verify-btn" data-id="${record.id}" data-plate="${record.plate_number}">复核</button>` : ''}
                </td>
                <td>${new Date(record.created_at).toLocaleString()}</td>
            `;
            recordsBody.appendChild(row);
        });

        // 添加复核按钮点击事件
        document.querySelectorAll('.verify-btn').forEach(btn => {
            btn.addEventListener('click', function() {
                const recordId = this.getAttribute('data-id');
                const plateNumber = this.getAttribute('data-plate');
                openVerifyModal(recordId, plateNumber);
            });
        });

        // 添加图片点击事件
        document.querySelectorAll('.plate-image').forEach(img => {
            img.addEventListener('click', function() {
                const imageUrl = this.getAttribute('data-image');
                openImageModal(imageUrl);
            });
        });

        // 渲染分页控件
        renderPagination(data);
    })
    .catch(error => {
        console.error('Error:', error);
        alert('加载记录失败');
    });
}

function renderPagination(data) {
    const paginationEl = document.getElementById('pagination');
    const pageInfoEl = document.getElementById('page-info');

    if (!paginationEl) return;

    const total = data.total || 0;
    const page = data.page || 1;
    const pages = data.pages || 1;
    const per_page = data.per_page || 15;

    // 更新分页信息
    if (pageInfoEl) {
        const start = (page - 1) * per_page + 1;
        const end = Math.min(page * per_page, total);
        pageInfoEl.textContent = `共 ${total} 条记录，显示第 ${start}-${end} 条`;
    }

    let html = '';

    html += `<li class="page-item ${page <= 1 ? 'disabled' : ''}">
        <a class="page-link" href="#" data-page="${page - 1}">&laquo;</a>
    </li>`;

    const maxVisiblePages = 5;
    let startPage = Math.max(1, page - Math.floor(maxVisiblePages / 2));
    let endPage = Math.min(pages, startPage + maxVisiblePages - 1);

    if (endPage - startPage < maxVisiblePages - 1) {
        startPage = Math.max(1, endPage - maxVisiblePages + 1);
    }

    if (startPage > 1) {
        html += `<li class="page-item"><a class="page-link" href="#" data-page="1">1</a></li>`;
        if (startPage > 2) {
            html += `<li class="page-item disabled"><span class="page-link">...</span></li>`;
        }
    }

    for (let i = startPage; i <= endPage; i++) {
        html += `<li class="page-item ${i === page ? 'active' : ''}">
            <a class="page-link" href="#" data-page="${i}">${i}</a>
        </li>`;
    }

    if (endPage < pages) {
        if (endPage < pages - 1) {
            html += `<li class="page-item disabled"><span class="page-link">...</span></li>`;
        }
        html += `<li class="page-item"><a class="page-link" href="#" data-page="${pages}">${pages}</a></li>`;
    }

    html += `<li class="page-item ${page >= pages ? 'disabled' : ''}">
        <a class="page-link" href="#" data-page="${page + 1}">&raquo;</a>
    </li>`;

    paginationEl.innerHTML = html;

    paginationEl.querySelectorAll('.page-link').forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const targetPage = parseInt(this.getAttribute('data-page'));
            if (targetPage >= 1 && targetPage <= pages && targetPage !== page) {
                window.currentPage = targetPage;
                loadRecords();
            }
        });
    });
}

function openVerifyModal(recordId, plateNumber) {
    document.getElementById('record-id').value = recordId;
    document.getElementById('plate-number').value = plateNumber;
    const modal = new bootstrap.Modal(document.getElementById('verifyModal'));
    modal.show();
}

function openImageModal(imageUrl) {
    document.getElementById('modal-image').src = imageUrl;
    const modal = new bootstrap.Modal(document.getElementById('imageModal'));
    modal.show();
    initImageZoom();
}

function saveVerify() {
    const recordId = document.getElementById('record-id').value;
    const plateNumber = document.getElementById('plate-number').value;
    
    fetch(`/api/recognition/records/${recordId}/verify`, {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + localStorage.getItem('token')
        },
        body: JSON.stringify({ plate_number: plateNumber })
    })
    .then(response => response.json())
    .then(data => {
        if (data.message === 'Record verified successfully') {
            alert('复核成功');
            const modal = bootstrap.Modal.getInstance(document.getElementById('verifyModal'));
            modal.hide();
            loadRecords();
        } else {
            alert('复核失败: ' + data.message);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('复核失败，请检查网络连接');
    });
}

function exportRecords() {
    fetch('/api/recognition/records/export', {
        headers: {
            'Authorization': 'Bearer ' + localStorage.getItem('token')
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.excel_data) {
            // 将Base64编码的Excel数据转换回字节流
            const byteCharacters = atob(data.excel_data);
            const byteNumbers = new Array(byteCharacters.length);
            for (let i = 0; i < byteCharacters.length; i++) {
                byteNumbers[i] = byteCharacters.charCodeAt(i);
            }
            const byteArray = new Uint8Array(byteNumbers);
            const blob = new Blob([byteArray], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
            
            // 创建下载链接
            const url = URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.setAttribute('href', url);
            link.setAttribute('download', 'recognition_records.xlsx');
            link.style.visibility = 'hidden';
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('导出失败');
    });
}

function initImageZoom() {
    const container = document.getElementById('zoomContainer');
    const img = document.getElementById('modal-image');
    const zoomInBtn = document.getElementById('zoomInBtn');
    const zoomOutBtn = document.getElementById('zoomOutBtn');
    const zoomResetBtn = document.getElementById('zoomResetBtn');
    const zoomLevelEl = document.getElementById('zoomLevel');

    if (!container || !img) return;

    let scale = 1;
    let minScale = 0.25;
    let maxScale = 5;
    let zoomStep = 0.25;

    function applyZoom() {
        img.style.transform = `scale(${scale})`;
        if (zoomLevelEl) zoomLevelEl.textContent = Math.round(scale * 100) + '%';
        if (zoomInBtn) zoomInBtn.disabled = scale >= maxScale;
        if (zoomOutBtn) zoomOutBtn.disabled = scale <= minScale;
    }

    function resetZoom() {
        scale = 1;
        container.scrollLeft = (container.scrollWidth - container.clientWidth) / 2;
        container.scrollTop = (container.scrollHeight - container.clientHeight) / 2;
        applyZoom();
    }

    img.onload = resetZoom;

    if (zoomInBtn) zoomInBtn.addEventListener('click', function() {
        if (scale < maxScale) { scale = Math.min(scale + zoomStep, maxScale); applyZoom(); }
    });

    if (zoomOutBtn) zoomOutBtn.addEventListener('click', function() {
        if (scale > minScale) { scale = Math.max(scale - zoomStep, minScale); applyZoom(); }
    });

    if (zoomResetBtn) zoomResetBtn.addEventListener('click', resetZoom);

    container.addEventListener('wheel', function(e) {
        e.preventDefault();
        const delta = e.deltaY > 0 ? -zoomStep : zoomStep;
        if (delta < 0 && scale <= minScale) return;
        if (delta > 0 && scale >= maxScale) return;
        scale = Math.min(Math.max(scale + delta, minScale), maxScale);
        applyZoom();
    }, { passive: false });

    resetZoom();
}
