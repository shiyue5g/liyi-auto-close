@echo off
chcp 65001 >nul
title 公告自动关闭助手
echo ========================================
echo   公告自动关闭助手 - Windows 版本
echo ========================================
echo.

REM 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3.8+
    echo.
    echo 下载地址: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

echo [信息] Python 已安装
python --version
echo.
echo [信息] 启动公告自动关闭助手...
echo.

REM 运行主程序
python "%~dp0auto_close_announcement.py" %*

echo.
pause
