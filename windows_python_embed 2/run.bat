@echo off
chcp 65001 >nul
title 公告自动关闭助手
echo ========================================
echo   公告自动关闭助手
echo ========================================
echo.
echo [提示] 请确保 Chrome 以调试模式运行:
echo        chrome.exe --remote-debugging-port=9225
echo.
echo [信息] 启动中...
echo.
python "%~dp0auto_close_announcement.py" %*
echo.
pause
