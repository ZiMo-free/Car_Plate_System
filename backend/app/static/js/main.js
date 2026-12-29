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
    
    // 上传表单提交
    const uploadForm = document.getElementById('uploadForm');
    if (uploadForm) {
        const fileInput = document.getElementById('fileInput');
        const uploadArea = document.getElementById('upload-area');

        if (uploadArea && fileInput) {
            uploadArea.addEventListener('click', function() {
                fileInput.click();
            });

            uploadArea.addEventListener('dragover', function(e) {
                e.preventDefault();
                this.style.borderColor = 'var(--primary-color)';
                this.style.background = 'rgba(67, 97, 238, 0.05)';
            });
            uploadArea.addEventListener('dragleave', function(e) {
                e.preventDefault();
                this.style.borderColor = 'var(--border-color)';
                this.style.background = 'transparent';
            });
            uploadArea.addEventListener('drop', function(e) {
                e.preventDefault();
                this.style.borderColor = 'var(--border-color)';
                this.style.background = 'transparent';
                const files = e.dataTransfer.files;
                if (files.length > 0 && files[0].type.startsWith('image/')) {
                    fileInput.files = files;
                    this.querySelector('p').textContent = files[0].name;
                    this.style.borderColor = 'var(--success-color)';
                    this.style.background = 'rgba(16, 185, 129, 0.05)';
                    showImagePreview(files[0]);
                }
            });

            fileInput.addEventListener('change', function() {
                if (this.files.length > 0) {
                    uploadArea.querySelector('p').textContent = this.files[0].name;
                    uploadArea.style.borderColor = 'var(--success-color)';
                    uploadArea.style.background = 'rgba(16, 185, 129, 0.05)';
                    showImagePreview(this.files[0]);
                }
            });

            function showImagePreview(file) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    const previewImg = document.getElementById('preview-img');
                    const previewDiv = document.getElementById('image-preview');
                    previewImg.src = e.target.result;
                    previewDiv.style.display = 'block';
                    previewImg.style.cursor = 'pointer';
                    previewImg.onclick = function() {
                            document.getElementById('modalImage').src = this.src;
                            new bootstrap.Modal(document.getElementById('imageModal')).show();
                            initImageZoom();
                        };
                };
                reader.readAsDataURL(file);
            }
        }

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
            
            const uploadUrl = '/api/recognition/upload';
            console.log('Upload URL:', uploadUrl);
            fetch(uploadUrl, {
                method: 'POST',
                headers: {
                    'Authorization': 'Bearer ' + localStorage.getItem('token')
                },
                body: formData
            })
            .then(response => {
                if (!response.ok) {
                    return response.json().then(err => {
                        throw new Error(err.message || `服务器错误 (${response.status})`);
                    });
                }
                return response.json();
            })
            .then(data => {
                if (data.plate_number) {
                    const reader = new FileReader();
                    reader.onload = function(e) {
                        const imgSrc = e.target.result;
                        document.getElementById('image-preview').style.display = 'none';
                        document.getElementById('result').innerHTML = `
                            <h5>车牌号: <span class="text-primary">${data.plate_number}</span></h5>
                            <p>置信度: ${(data.confidence * 100).toFixed(2)}%</p>
                            <div class="mt-3 text-center">
                                <img src="${imgSrc}" alt="识别图片" style="max-width: 100%; max-height: 320px; cursor: pointer; border-radius: var(--radius-md);" class="result-image">
                            </div>
                        `;
                        document.querySelector('.result-image').onclick = function() {
                            document.getElementById('modalImage').src = this.src;
                            new bootstrap.Modal(document.getElementById('imageModal')).show();
                            initImageZoom();
                        };
                    };
                    reader.readAsDataURL(file);
                } else {
                    document.getElementById('result').innerHTML = '<p class="text-danger">识别失败: ' + (data.message || '未知错误') + '</p>';
                }
            })
            .catch(error => {
                console.error('Error:', error);
                document.getElementById('result').innerHTML = '<p class="text-danger">识别失败: ' + error.message + '</p>';
            });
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

    // 视频帧识别功能
    initVideoRecognition();
});

function checkLoginStatus() {
    const token = localStorage.getItem('token');
    const user = localStorage.getItem('user');

    console.log('Current URL:', window.location.href);
    console.log('Token:', token);
    console.log('User:', user);

    if (!token || !user) {
        console.log('No token or user, redirecting to login');
        window.location.href = '/login.html';
        return;
    }

    // 暂时跳过token验证，直接显示管理员链接
    console.log('Skipping token verification for now');
    const userObj = JSON.parse(user);
    if (userObj.role === 'admin') {
        document.getElementById('admin-link').style.display = 'block';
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

function initVideoRecognition() {
    const videoFileInput = document.getElementById('videoFileInput');
    const videoPlayer = document.getElementById('videoPlayer');
    const captureBtn = document.getElementById('captureBtn');
    const recognizeVideoBtn = document.getElementById('recognizeVideoBtn');
    const hiddenCanvas = document.getElementById('hiddenCanvas');

    if (!videoFileInput || !videoPlayer) return;

    let currentFrameDataUrl = null;

    // 视频文件选择
    videoFileInput.addEventListener('change', function(e) {
        const file = e.target.files[0];
        if (!file) return;

        const url = URL.createObjectURL(file);
        videoPlayer.src = url;
        videoPlayer.style.display = 'block';
        const placeholder = document.getElementById('video-placeholder');
        if (placeholder) placeholder.style.display = 'none';
        videoPlayer.load();

        videoPlayer.onloadeddata = function() {
            captureBtn.disabled = false;
            recognizeVideoBtn.disabled = false;
        };
    });

    // 截取当前帧
    captureBtn.addEventListener('click', function() {
        if (videoPlayer.readyState < 2) {
            alert('视频尚未加载完成，请稍候');
            return;
        }

        // 暂停视频，确保截取的帧与显示一致
        videoPlayer.pause();

        const canvas = hiddenCanvas;
        const ctx = canvas.getContext('2d');

        canvas.width = videoPlayer.videoWidth;
        canvas.height = videoPlayer.videoHeight;

        ctx.drawImage(videoPlayer, 0, 0, canvas.width, canvas.height);

        currentFrameDataUrl = canvas.toDataURL('image/png');

        // 右侧显示截取的帧（只显示一张）
        const videoResultDiv = document.getElementById('video-result');
        const framePreview = document.getElementById('frame-preview');
        if (framePreview) framePreview.style.display = 'none';
        if (videoResultDiv) {
            videoResultDiv.innerHTML = `
                <p class="text-secondary mb-2">📸 已截取当前帧，点击图片可预览</p>
                <img src="${currentFrameDataUrl}" alt="截取的视频帧" style="max-width: 100%; max-height: 280px; cursor: pointer; border-radius: var(--radius-md);" class="video-result-img">
            `;
            const vImg = videoResultDiv.querySelector('.video-result-img');
            if (vImg) {
                vImg.onclick = function() {
                    document.getElementById('modalImage').src = this.src;
                    new bootstrap.Modal(document.getElementById('imageModal')).show();
                    initImageZoom();
                };
            }
        }

        alert('帧截取成功！');
    });

    // 识别当前帧
    recognizeVideoBtn.addEventListener('click', function() {
        if (!currentFrameDataUrl) {
            alert('请先截取视频帧');
            return;
        }

        // 将 base64 转换为 Blob
        fetch(currentFrameDataUrl)
            .then(res => res.blob())
            .then(blob => {
                const formData = new FormData();
                formData.append('file', blob, 'frame.png');

                // 显示加载状态
                document.getElementById('video-result').innerHTML = '<p>识别中...</p>';

                return fetch('/api/recognition/upload', {
                    method: 'POST',
                    headers: {
                        'Authorization': 'Bearer ' + localStorage.getItem('token')
                    },
                    body: formData
                });
            })
            .then(response => {
                if (!response.ok) {
                    return response.json().then(err => {
                        throw new Error(err.message || `服务器错误 (${response.status})`);
                    });
                }
                return response.json();
            })
            .then(data => {
                if (data.plate_number) {
                    document.getElementById('video-result').innerHTML = `
                        <h5>车牌号: <span class="text-primary">${data.plate_number}</span></h5>
                        <p>置信度: ${(data.confidence * 100).toFixed(2)}%</p>
                        <div class="mt-3 text-center">
                            <img src="${currentFrameDataUrl}" alt="视频帧" style="max-width: 300px; max-height: 200px; cursor: pointer; border-radius: 8px;" class="video-result-image">
                        </div>
                    `;
                    // 视频帧图片点击放大
                    const vImg = document.querySelector('.video-result-image');
                    if (vImg) {
                        vImg.onclick = function() {
                            document.getElementById('modalImage').src = this.src;
                            new bootstrap.Modal(document.getElementById('imageModal')).show();
                        };
                    }
                } else {
                    document.getElementById('video-result').innerHTML = '<p class="text-danger">识别失败: ' + (data.message || '未知错误') + '</p>';
                }
            })
            .catch(error => {
                console.error('Error:', error);
                document.getElementById('video-result').innerHTML = '<p class="text-danger">识别失败: ' + error.message + '</p>';
            });
    });
}

function initImageZoom() {
    const container = document.getElementById('zoomContainer');
    const img = document.getElementById('modalImage');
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
        zoomInBtn.disabled = scale >= maxScale;
        zoomOutBtn.disabled = scale <= minScale;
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
