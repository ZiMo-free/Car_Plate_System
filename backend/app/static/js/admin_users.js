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

    // 加载用户列表
    loadUsers();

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

function loadUsers() {
    fetch('/api/admin/users', {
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
                    ${user.role !== 'admin' ? `<button class="btn btn-sm btn-warning reset-pwd-btn me-1" data-id="${user.id}" data-username="${user.username}">重置密码</button>` : ''}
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
        
        // 添加重置密码按钮点击事件
        document.querySelectorAll('.reset-pwd-btn').forEach(btn => {
            btn.addEventListener('click', function() {
                const userId = this.getAttribute('data-id');
                const username = this.getAttribute('data-username');
                const newPassword = prompt(`请输入用户 ${username} 的新密码：`);
                if (newPassword && newPassword.trim()) {
                    resetPassword(userId, newPassword.trim());
                } else if (newPassword === '') {
                    alert('密码不能为空！');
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
    fetch(`/api/admin/users/${userId}`, {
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

function resetPassword(userId, newPassword) {
    fetch(`/api/admin/users/${userId}/reset-password`, {
        method: 'PUT',
        headers: {
            'Authorization': 'Bearer ' + localStorage.getItem('token'),
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ password: newPassword })
    })
    .then(response => response.json())
    .then(data => {
        if (data.message && data.message.includes('密码已重置')) {
            alert(data.message);
        } else {
            alert('重置失败: ' + (data.message || '未知错误'));
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('重置失败，请检查网络连接');
    });
}
