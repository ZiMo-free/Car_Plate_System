document.addEventListener('DOMContentLoaded', function() {
    // 启动时钟
    updateClock();
    setInterval(updateClock, 1000);

    // 检查登录状态和权限
    checkAdminStatus();
    
    // 退出登录
    document.getElementById('logout-btn').addEventListener('click', function(e) {
        e.preventDefault();
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        window.location.href = '/login.html';
    });

    // 加载配置
    loadConfig();

    // 保存配置
    document.getElementById('configForm').addEventListener('submit', function(e) {
        e.preventDefault();
        saveConfig();
    });

    // 保存存储配置
    const storageConfigForm = document.getElementById('storageConfigForm');
    if (storageConfigForm) {
        storageConfigForm.addEventListener('submit', function(e) {
            e.preventDefault();
            saveStorageConfig();
        });
    }

    // 保存安全配置
    const securityConfigForm = document.getElementById('securityConfigForm');
    if (securityConfigForm) {
        securityConfigForm.addEventListener('submit', function(e) {
            e.preventDefault();
            saveSecurityConfig();
        });
    }

    // 立即清理过期数据
    const cleanupBtn = document.getElementById('cleanupBtn');
    if (cleanupBtn) {
        cleanupBtn.addEventListener('click', function() {
            if (confirm('确定要清理所有过期数据吗？此操作不可恢复！')) {
                cleanupExpiredData();
            }
        });
    }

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

function checkAdminStatus() {
    const token = localStorage.getItem('token');
    const user = localStorage.getItem('user');
    
    if (!token || !user) {
        window.location.href = '/login.html';
        return;
    }
    
    // 检查是否为管理员
    const userObj = JSON.parse(user);
    if (userObj.role !== 'admin') {
        alert('权限不足，只有管理员可以访问后台');
        window.location.href = '/index.html';
        return;
    }

    const welcomeText = document.getElementById('welcome-text');
    if (welcomeText) {
        welcomeText.style.color = '#FFD700';
        welcomeText.textContent = '你好，管理员';
    }
}

function loadConfig() {
    fetch('/api/admin/config', {
        headers: {
            'Authorization': 'Bearer ' + localStorage.getItem('token')
        }
    })
    .then(response => response.json())
    .then(data => {
        // 基本设置
        if (data.confidence_threshold) {
            document.getElementById('confidence_threshold').value = data.confidence_threshold.value;
        }
        if (data.model_type) {
            document.getElementById('model_type').value = data.model_type.value;
        }
        if (data.model_path) {
            document.getElementById('model_path').value = data.model_path.value;
        }
        if (data.upload_folder) {
            document.getElementById('upload_folder').value = data.upload_folder.value;
        }

        // 存储设置
        if (data.record_retention_days) {
            document.getElementById('record_retention_days').value = data.record_retention_days.value;
        } else {
            document.getElementById('record_retention_days').value = '30';
        }

        // 安全设置
        if (data.password_min_length) {
            document.getElementById('password_min_length').value = data.password_min_length.value;
        } else {
            document.getElementById('password_min_length').value = '3';
        }
        if (data.max_login_fail_count) {
            document.getElementById('max_login_fail_count').value = data.max_login_fail_count.value;
        } else {
            document.getElementById('max_login_fail_count').value = '5';
        }
        if (data.lock_duration_minutes) {
            document.getElementById('lock_duration_minutes').value = data.lock_duration_minutes.value;
        } else {
            document.getElementById('lock_duration_minutes').value = '30';
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('加载配置失败');
    });
}

function saveConfig() {
    const configs = {
        confidence_threshold: document.getElementById('confidence_threshold').value,
        model_type: document.getElementById('model_type').value,
        model_path: document.getElementById('model_path').value,
        upload_folder: document.getElementById('upload_folder').value
    };
    
    // 逐个更新配置
    const promises = Object.entries(configs).map(([key, value]) => {
        return fetch(`/api/admin/config/${key}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + localStorage.getItem('token')
            },
            body: JSON.stringify({ value })
        }).then(response => response.json());
    });
    
    Promise.all(promises)
    .then(results => {
        alert('配置保存成功');
        loadConfig();
    })
    .catch(error => {
        console.error('Error:', error);
        alert('保存配置失败，请检查网络连接');
    });
}

function saveStorageConfig() {
    const recordRetentionDays = document.getElementById('record_retention_days').value;

    fetch('/api/admin/config/record_retention_days', {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': 'Bearer ' + localStorage.getItem('token')
        },
        body: JSON.stringify({ value: recordRetentionDays })
    })
    .then(response => response.json())
    .then(data => {
        alert('存储配置保存成功');
    })
    .catch(error => {
        console.error('Error:', error);
        alert('保存存储配置失败，请检查网络连接');
    });
}

function saveSecurityConfig() {
    const configs = {
        password_min_length: document.getElementById('password_min_length').value,
        max_login_fail_count: document.getElementById('max_login_fail_count').value,
        lock_duration_minutes: document.getElementById('lock_duration_minutes').value
    };

    const promises = Object.entries(configs).map(([key, value]) => {
        return fetch(`/api/admin/config/${key}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': 'Bearer ' + localStorage.getItem('token')
            },
            body: JSON.stringify({ value })
        }).then(response => response.json());
    });

    Promise.all(promises)
    .then(results => {
        alert('安全配置保存成功');
    })
    .catch(error => {
        console.error('Error:', error);
        alert('保存安全配置失败，请检查网络连接');
    });
}

function cleanupExpiredData() {
    const cleanupResult = document.getElementById('cleanupResult');
    if (cleanupResult) {
        cleanupResult.innerHTML = '<p class="text-info">正在清理...</p>';
    }

    fetch('/api/admin/cleanup', {
        method: 'POST',
        headers: {
            'Authorization': 'Bearer ' + localStorage.getItem('token')
        }
    })
    .then(response => response.json())
    .then(data => {
        if (cleanupResult) {
            cleanupResult.innerHTML = `<div class="alert alert-success">${data.message}</div>`;
        }
        alert(data.message);
    })
    .catch(error => {
        console.error('Error:', error);
        if (cleanupResult) {
            cleanupResult.innerHTML = '<div class="alert alert-danger">清理失败，请检查网络连接</div>';
        }
    });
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
