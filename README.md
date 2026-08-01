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