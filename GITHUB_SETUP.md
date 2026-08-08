# GitHub Actions 编译 Windows EXE - 完整指南

## 准备工作

确保你已经：
- 有 GitHub 账号（https://github.com/signup）
- 在浏览器中登录 GitHub

---

## 第一步：在 GitHub 创建仓库

1. 打开浏览器，访问：https://github.com/new
2. 填写：
   - **Repository name**: `liyi-auto-close`
   - **Description**: 公告自动关闭助手
   - 选择 **Public**（公开）
   - **不勾选** "Add a README file"
3. 点击 **Create repository**
4. 复制页面上显示的 **HTTPS 地址**（格式：`https://github.com/你的用户名/liyi-auto-close.git`）

---

## 第二步：推送代码到 GitHub

打开终端，执行以下命令：

```bash
# 进入项目目录
cd /Users/wangkai/Documents/Codex/liyiauto

# 添加远程仓库（替换下面的地址为你刚才复制的地址）
git remote add origin https://github.com/YOUR_USERNAME/liyi-auto-close.git

# 重命名主分支
git branch -M main

# 推送代码（会弹出浏览器让你登录 GitHub 授权）
git push -u origin main
```

**注意**：第一次推送时，浏览器会弹出 GitHub 登录页面，登录后点击 "Authorize" 授权即可。

---

## 第三步：等待编译并下载 EXE

推送完成后：

1. 打开浏览器访问：https://github.com/YOUR_USERNAME/liyi-auto-close/actions
2. 等待 workflow 自动运行（约 2-3 分钟）
3. 点击最新的 workflow run
4. 在右侧 **Artifacts** 区域下载 `公告自动关闭助手.zip`
5. 解压后运行 `公告自动关闭助手.exe`

---

## 手动触发编译（如果自动触发失败）

1. 访问：https://github.com/YOUR_USERNAME/liyi-auto-close/actions
2. 点击左侧 **Build Windows EXE**
3. 点击右上角 **Run workflow** 按钮
4. 等待编译完成

---

## 使用方法

编译好的 EXE 运行方式：

```
公告自动关闭助手.exe -u "你的网站域名"
```

Chrome 需要先以调试模式启动：
```
chrome.exe --remote-debugging-port=9225 --user-data-dir="D:\chrome_data"
```

---

## 常见问题

**Q: 推送时提示认证失败？**
A: 确保浏览器已登录 GitHub，授权页面点击 "Authorize"。

**Q: Actions 一直显示 pending？**
A: 检查仓库设置 -> Actions -> General -> 确保允许所有分支运行 Actions。

**Q: 下载不到 EXE？**
A: 在 Actions 页面点击 workflow run -> 右侧 Artifacts 区域应该有下载链接。
