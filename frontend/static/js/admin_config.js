document.addEventListener('DOMContentLoaded', function() {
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
}

function loadConfig() {
    fetch('http://localhost:5000/api/admin/config', {
        headers: {
            'Authorization': 'Bearer ' + localStorage.getItem('token')
        }
    })
    .then(response => response.json())
    .then(data => {
        document.getElementById('confidence_threshold').value = data.confidence_threshold.value;
        document.getElementById('model_path').value = data.model_path.value;
        document.getElementById('upload_folder').value = data.upload_folder.value;
    })
    .catch(error => {
        console.error('Error:', error);
        alert('加载配置失败');
    });
}

function saveConfig() {
    const configs = {
        confidence_threshold: document.getElementById('confidence_threshold').value,
        model_path: document.getElementById('model_path').value,
        upload_folder: document.getElementById('upload_folder').value
    };
    
    // 逐个更新配置
    const promises = Object.entries(configs).map(([key, value]) => {
        return fetch(`http://localhost:5000/api/admin/config/${key}`, {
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
