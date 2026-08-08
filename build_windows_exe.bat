@echo off
chcp 65001 >nul
title 打包 Windows EXE
echo ========================================
echo   公告自动关闭助手 - Windows EXE 打包
echo ========================================
echo.

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Python
    echo 请先安装 Python 3.8+: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [信息] Python 版本:
python --version
echo.

REM 安装依赖
echo [信息] 安装依赖...
pip install pyinstaller websocket-client requests -q
if errorlevel 1 (
    echo [错误] 依赖安装失败
    pause
    exit /b 1
)
echo [成功] 依赖安装完成
echo.

REM 打包
echo [信息] 开始打包...
pyinstaller --onefile --windowed --name "公告自动关闭助手" --clean --noconfirm auto_close_announcement.py
if errorlevel 1 (
    echo [错误] 打包失败
    pause
    exit /b 1
)

echo.
echo ========================================
echo   打包完成！
echo ========================================
echo.
echo 生成的 exe 文件位置:
echo   dist\公告自动关闭助手.exe
echo.
echo 使用说明:
echo   1. 确保 Chrome 以调试模式运行:
echo      chrome.exe --remote-debugging-port=9225
echo   2. 运行 exe 文件
echo   3. 按 Ctrl+C 停止
echo.
pause
