#!/bin/bash

# 启动脚本

echo "=== 车牌识别系统启动脚本 ==="

# 检查Python环境
echo "检查Python环境..."
python --version

# 进入后端目录
cd backend

# 安装依赖
echo "安装依赖..."
pip install -r requirements.txt

# 创建上传目录
if [ ! -d "uploads" ]; then
    mkdir uploads
    echo "创建上传目录成功"
fi

# 启动应用
echo "启动应用..."
python app.py
