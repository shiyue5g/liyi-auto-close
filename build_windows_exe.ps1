# PowerShell 版本的打包脚本
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  公告自动关闭助手 - Windows EXE 打包" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# 检查 Python
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Host "[错误] 未检测到 Python" -ForegroundColor Red
    Write-Host "请先安装 Python 3.8+: https://www.python.org/downloads/" -ForegroundColor Yellow
    Read-Host "按回车键退出"
    exit 1
}

Write-Host "[信息] Python 版本:" -ForegroundColor Green
python --version
Write-Host ""

# 安装依赖
Write-Host "[信息] 安装依赖..." -ForegroundColor Yellow
pip install pyinstaller websocket-client requests --quiet
if ($LASTEXITCODE -ne 0) {
    Write-Host "[错误] 依赖安装失败" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}
Write-Host "[成功] 依赖安装完成" -ForegroundColor Green
Write-Host ""

# 打包
Write-Host "[信息] 开始打包..." -ForegroundColor Yellow
pyinstaller --onefile --windowed --name "公告自动关闭助手" --clean --noconfirm auto_close_announcement.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "[错误] 打包失败" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  打包完成！" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "生成的 exe 文件位置:" -ForegroundColor Green
Write-Host "  dist\公告自动关闭助手.exe" -ForegroundColor White
Write-Host ""
Write-Host "使用说明:" -ForegroundColor Green
Write-Host "  1. 确保 Chrome 以调试模式运行:" -ForegroundColor White
Write-Host "     chrome.exe --remote-debugging-port=9225" -ForegroundColor Gray
Write-Host "  2. 运行 exe 文件" -ForegroundColor White
Write-Host "  3. 按 Ctrl+C 停止" -ForegroundColor White
Write-Host ""
Read-Host "按回车键退出"
