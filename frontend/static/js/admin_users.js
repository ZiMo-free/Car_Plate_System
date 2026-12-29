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
    
    // 加载用户列表
    loadUsers();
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

function loadUsers() {
    fetch('http://localhost:5000/api/admin/users', {
        headers: {
            'Authorization': 'Bearer ' + localStorage.getItem('token')
        }
    })
    .then(response => response.json())
    .then(data => {
        const usersBody = document.getElementById('users-body');
        usersBody.innerHTML = '';
        
        data.forEach(user => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td>${user.id}</td>
                <td>${user.username}</td>
                <td>${user.role === 'admin' ? '管理员' : '普通用户'}</td>
                <td>${new Date(user.created_at).toLocaleString()}</td>
                <td>
                    ${user.role !== 'admin' ? `<button class="btn btn-sm btn-danger delete-btn" data-id="${user.id}">删除</button>` : ''}
                </td>
            `;
            usersBody.appendChild(row);
        });
        
        // 添加删除按钮点击事件
        document.querySelectorAll('.delete-btn').forEach(btn => {
            btn.addEventListener('click', function() {
                const userId = this.getAttribute('data-id');
                if (confirm('确定要删除这个用户吗？')) {
                    deleteUser(userId);
                }
            });
        });
    })
    .catch(error => {
        console.error('Error:', error);
        alert('加载用户列表失败');
    });
}

function deleteUser(userId) {
    fetch(`http://localhost:5000/api/admin/users/${userId}`, {
        method: 'DELETE',
        headers: {
            'Authorization': 'Bearer ' + localStorage.getItem('token')
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.message === 'User deleted successfully') {
            alert('删除成功');
            loadUsers();
        } else {
            alert('删除失败: ' + data.message);
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('删除失败，请检查网络连接');
    });
}
