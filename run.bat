@echo off

echo === 车牌识别系统启动脚本 ===

REM 检查Python环境
echo 检查Python环境...
python --version

REM 进入后端目录
cd backend

REM 安装依赖
echo 安装依赖...
pip install -r requirements.txt

REM 创建上传目录
if not exist "uploads" (
    mkdir uploads
    echo 创建上传目录成功
)

REM 启动应用
echo 启动应用...
python app.py
