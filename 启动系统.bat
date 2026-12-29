@echo off
chcp 65001 >nul
title 车牌识别系统 - 启动中...

echo ========================================
echo      智能车牌识别管理系统
echo ========================================
echo.
echo [1/3] 正在启动服务器...
echo.

cd /d "%~dp0backend"
start /b python app.py

echo [2/3] 等待服务就绪...
timeout /t 3 /nobreak >nul

echo [3/3] 正在打开浏览器...
start http://127.0.0.1:5000

echo.
echo ========================================
echo   服务器已启动! 请勿关闭此窗口!
echo   访问地址: http://127.0.0.1:5000
echo   管理员账号: admin  密码: 使用已设置的管理员密码
echo   首次初始化密码由 backend\.env 中的 ADMIN_PASSWORD 决定
echo ========================================
echo.
echo 按 Ctrl+C 可停止服务器
echo.

pause >nul
