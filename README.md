# Video AI Studio

Video AI Studio 是一个 Windows 桌面视频自动转写客户端。

## 主要功能

- 从 Google Sheet 读取 `Waiting` 任务
- 分批处理任务，并自动处理到队列为空
- 使用 yt-dlp 下载视频
- 支持 Facebook、Instagram、TikTok 和 YouTube 链接
- 使用 FFmpeg 提取音频
- 使用 Groq Whisper 自动识别语言并转写
- 将状态、原文和语言写回 Google Sheet
- 支持一次粘贴多个视频链接并逐条转写
- 支持本地视频文件
- 支持窗口置顶和运行日志

## 工作流程

```text
FB Collector
→ Google Sheet
→ Video AI Studio
→ yt-dlp
→ FFmpeg
→ Groq Whisper
→ Google Sheet

## 如何发布新版本

本项目使用 GitHub Actions 自动构建和发布 Windows 版本。

每次发布新版本，只需要创建一个 Git Tag 并推送到 GitHub。

GitHub Actions 会自动完成：

1. 安装 Python 依赖
2. 安装 FFmpeg 和 FFprobe
3. 使用 PyInstaller 构建 Windows 桌面程序
4. 将程序目录压缩为 ZIP
5. 为最终 ZIP 生成 Artifact Attestation
6. 创建 GitHub Release
7. 由 `github-actions[bot]` 自动上传构建产物

### 1. 确保代码已经提交

```powershell
git status
git add .
git commit -m "你的改动说明"
git push origin main
```

### 2. 创建版本 Tag

例如发布 `v1.0.0`：

```powershell
git tag -a v1.0.0 -m "Release version 1.0.0"
```

### 3. 推送 Tag

```powershell
git push origin v1.0.0
```

推送后，GitHub Actions 会自动开始构建。

可以在仓库的 **Actions** 页面查看构建进度。

构建成功后，仓库的 **Releases** 页面会出现：

```text
VideoAIStudio-v1.0.0-windows.zip
```

### 重要说明

请勿在 GitHub 网页中手工创建 Release。

请勿手工上传、替换或删除 Release 文件。

审核平台要求构建产物必须由 GitHub Actions 使用默认 `GITHUB_TOKEN` 自动上传。

### 构建失败时

先查看 GitHub Actions 日志，修复问题并推送到 `main`。

然后删除失败的 Tag：

```powershell
git tag -d v1.0.0
git push origin :refs/tags/v1.0.0
```

重新创建并推送：

```powershell
git tag -a v1.0.0 -m "Release version 1.0.0"
git push origin v1.0.0
```

必须等 GitHub Actions 构建成功、Release 自动生成并且 Attestation 创建成功后，才能提交“软件”类型的安全审核。