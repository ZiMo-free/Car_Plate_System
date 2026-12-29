document.addEventListener('DOMContentLoaded', function() {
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
    
    // 导出按钮点击事件
    document.getElementById('export-btn').addEventListener('click', function() {
        exportRecords();
    });
    
    // 保存复核结果
    document.getElementById('save-verify').addEventListener('click', function() {
        saveVerify();
    });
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
    }
}

function loadRecords() {
    fetch('http://localhost:5000/api/recognition/records', {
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
                <td><img src="/${record.image_path}" alt="车牌" style="width: 100px; height: auto;"></td>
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
    })
    .catch(error => {
        console.error('Error:', error);
        alert('加载记录失败');
    });
}

function openVerifyModal(recordId, plateNumber) {
    document.getElementById('record-id').value = recordId;
    document.getElementById('plate-number').value = plateNumber;
    const modal = new bootstrap.Modal(document.getElementById('verifyModal'));
    modal.show();
}

function saveVerify() {
    const recordId = document.getElementById('record-id').value;
    const plateNumber = document.getElementById('plate-number').value;
    
    fetch(`http://localhost:5000/api/recognition/records/${recordId}/verify`, {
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
    fetch('http://localhost:5000/api/recognition/records/export', {
        headers: {
            'Authorization': 'Bearer ' + localStorage.getItem('token')
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.csv_data) {
            // 创建CSV文件并下载
            const blob = new Blob([data.csv_data], { type: 'text/csv;charset=utf-8;' });
            const url = URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.setAttribute('href', url);
            link.setAttribute('download', 'recognition_records.csv');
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
