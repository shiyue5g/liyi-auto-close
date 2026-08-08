@echo off
chcp 65001 >nul
echo ============================================================
echo   公告自动关闭助手 - Windows 启动器
echo ============================================================
echo.

:: 设置工作目录
set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

:: 检查 Python 是否可用
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] Python 未安装或未添加到 PATH
    echo 请运行: setup_python.bat
    pause
    exit /b 1
)

:: 启动脚本
echo [信息] 正在启动公告自动关闭助手...
echo [信息] 按 Ctrl+C 停止
echo.

python auto_close_announcement.py -c config.json --debug

echo.
echo [信息] 程序已退出
pause
