# 公告自动关闭助手

自动关闭 Chrome 公告弹窗的自动化工具。

## 功能

连接远程 Chrome DevTools Protocol (CDP)，自动检测并点击页面中的公告关闭按钮。

## 使用方法

### Windows 使用

1. **安装 Python**（如果尚未安装）
   - 下载地址: https://www.python.org/downloads/
   - 安装时勾选 "Add Python to PATH"

2. **安装依赖**
   ```batch
   pip install websocket-client requests
   ```

3. **运行程序**
   ```batch
   # 方式1: 双击运行批处理文件
   windows_launcher.bat
   
   # 方式2: 命令行运行
   python auto_close_announcement.py
   
   # 方式3: 指定目标页面
   python auto_close_announcement.py -u "your-website.com"
   
   # 方式4: 修改轮询间隔
   python auto_close_announcement.py -i 1.0
   ```

### Chrome 配置

确保 Chrome 以远程调试模式启动：
```
chrome.exe --remote-debugging-port=9225 --user-data-dir="D:\chrome_data"
```

## 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `-p, --port` | Chrome 调试端口 | 9225 |
| `-u, --url` | 目标页面 URL（包含匹配） | 全部标签页 |
| `-s, --selector` | 关闭按钮选择器 | `.ui_close` |
| `-i, --interval` | 轮询间隔（秒） | 2.0 |
| `-n, --max-polls` | 最大轮询次数（0=无限） | 0 |
| `-c, --config` | 配置文件路径 | - |

## 配置文件

创建 `config.json` 自定义配置：
```json
{
  "chrome_debug_port": 9225,
  "target_url": "",
  "selector": ".ui_close",
  "poll_interval_sec": 2.0,
  "max_polls": 0
}
```

## 文件说明

- `auto_close_announcement.py` - 主程序
- `windows_launcher.bat` - Windows 启动脚本
- `config.json` - 配置文件
- `requirements.txt` - Python 依赖
- `README.md` - 说明文档

## 注意事项

- 程序会持续运行直到手动停止（Ctrl+C）
- 确保 Chrome 以调试模式运行且端口可达
- 公告按钮必须可见（display != none）才能被检测到
