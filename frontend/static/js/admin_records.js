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
    
    // 加载记录列表
    loadRecords();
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

function loadRecords() {
    fetch('http://localhost:5000/api/admin/records', {
        headers: {
            'Authorization': 'Bearer ' + localStorage.getItem('token')
        }
    })
    .then(response => response.json())
    .then(data => {
        const recordsBody = document.getElementById('records-body');
        recordsBody.innerHTML = '';
        
        data.forEach(record => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${record.id}</td>
                <td>${record.username}</td>
                <td><img src="/${record.image_path}" alt="车牌" style="width: 100px; height: auto;"></td>
                <td>${record.plate_number}</td>
                <td>${(record.confidence * 100).toFixed(2)}%</td>
                <td>${record.is_verified ? '<span class="text-success">已复核</span>' : '<span class="text-warning">未复核</span>'}</td>
                <td><button class="btn btn-sm btn-danger delete-btn" data-id="${record.id}">删除</button></td>
                <td>${new Date(record.created_at).toLocaleString()}</td>
            `;
            recordsBody.appendChild(row);
        });
        
        // 添加删除按钮点击事件
        document.querySelectorAll('.delete-btn').forEach(btn => {
            btn.addEventListener('click', function() {
                const recordId = this.getAttribute('data-id');
                if (confirm('确定要删除这条记录吗？')) {
                    deleteRecord(recordId);
                }
            });
        });
    })
    .catch(error => {
        console.error('Error:', error);
        alert('加载记录列表失败');
    });
}

function deleteRecord(recordId) {
    fetch(`http://localhost:5000/api/admin/records/${recordId}`, {
        method: 'DELETE',
        headers: {
            'Authorization': 'Bearer ' + localStorage.getItem('token')
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.message === 'Record deleted successfully') {
            alert('删除成功');
            loadRecords();
        } else {
            alert('删除失败: ' + data.message);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('删除失败，请检查网络连接');
    });
}
