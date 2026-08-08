# GitHub Actions 编译 Windows EXE 指南

## 第一步：创建 GitHub 仓库

打开浏览器，访问 https://github.com/new

创建一个新的公开仓库，仓库名建议：`liyi-auto-close`

## 第二步：推送代码到 GitHub

在终端执行以下命令（复制粘贴整段）：

```bash
cd /Users/wangkai/Documents/Codex/liyiauto

# 添加远程仓库（替换 YOUR_USERNAME 为你的 GitHub 用户名）
git remote add origin https://github.com/YOUR_USERNAME/liyi-auto-close.git

# 推送代码
git branch -M main
git push -u origin main
```

## 第三步：触发编译

推送完成后，GitHub Actions 会自动触发编译。

访问：https://github.com/YOUR_USERNAME/liyi-auto-close/actions

等待编译完成（约 2-3 分钟），在 Actions 页面点击最新的 workflow run，
在右侧 Artifacts 区域下载 `公告自动关闭助手.exe`。

---

## 如果 GitHub Actions 自动触发失败，手动触发：

```bash
# 手动触发 workflow（需要 gh CLI，如果没有请先安装）
gh workflow run build-windows.yml
```

或手动在 GitHub 网页点击 "Run workflow" 按钮。
