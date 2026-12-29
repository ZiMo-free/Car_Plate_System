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
    
    // 上传表单提交
    const uploadForm = document.getElementById('uploadForm');
    if (uploadForm) {
        uploadForm.addEventListener('submit', function(e) {
            e.preventDefault();
            const fileInput = document.getElementById('fileInput');
            const file = fileInput.files[0];
            
            if (!file) {
                alert('请选择图片');
                return;
            }
            
            const formData = new FormData();
            formData.append('file', file);
            
            // 显示加载状态
            document.getElementById('result').innerHTML = '<p>识别中...</p>';
            
            fetch('http://localhost:5000/api/recognition/upload', {
                method: 'POST',
                headers: {
                    'Authorization': 'Bearer ' + localStorage.getItem('token')
                },
                body: formData
            })
            .then(response => response.json())
            .then(data => {
                if (data.plate_number) {
                    // 显示结果
                    document.getElementById('result').innerHTML = `
                        <h5>车牌号: <span class="text-primary">${data.plate_number}</span></h5>
                        <p>置信度: ${(data.confidence * 100).toFixed(2)}%</p>
                    `;
                    
                    // 显示图片预览
                    const reader = new FileReader();
                    reader.onload = function(e) {
                        document.getElementById('preview-img').src = e.target.result;
                        document.getElementById('image-preview').style.display = 'block';
                    };
                    reader.readAsDataURL(file);
                } else {
                    document.getElementById('result').innerHTML = '<p class="text-danger">识别失败: ' + (data.message || '未知错误') + '</p>';
                }
            })
            .catch(error => {
                console.error('Error:', error);
                document.getElementById('result').innerHTML = '<p class="text-danger">识别失败，请检查网络连接</p>';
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
    }
}
