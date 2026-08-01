from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import urlparse

try:
    import yt_dlp
except ImportError as error:
    raise ImportError(
        "没有安装 yt-dlp。\n"
        "请运行：python -m pip install -U yt-dlp"
    ) from error


LogCallback = Callable[[str], None]


class VideoDownloader:
    """
    使用 yt-dlp 下载视频。

    任务处理器调用方式：

        downloader.download(
            url=job.url,
            job_id=job.job_id,
            output_dir=task_dir
        )

    返回最终下载文件的 Path。
    """

    def __init__(
        self,
        temp_dir: str | Path,
        log_callback: Optional[LogCallback] = None,
        ffmpeg_location: str | Path | None = None,
    ) -> None:
        self.temp_dir = Path(temp_dir).expanduser().resolve()
        self.temp_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self.log_callback = (
            log_callback
            if log_callback is not None
            else print
        )

        self.ffmpeg_location = (
            str(
                Path(ffmpeg_location)
                .expanduser()
                .resolve()
            )
            if ffmpeg_location
            else None
        )

        self._last_percent = -1

    def download(
        self,
        url: str,
        job_id: str,
        output_dir: str | Path,
    ) -> Path:
        """
        下载单个视频并返回最终文件路径。

        参数：
            url:
                视频页面链接。

            job_id:
                任务唯一 ID，用于生成安全文件名。

            output_dir:
                当前任务临时目录。

        返回：
            下载完成后的媒体文件路径。
        """
        clean_url = str(url or "").strip()
        clean_job_id = str(job_id or "").strip()

        if not clean_url:
            raise VideoDownloadError(
                "视频链接不能为空。"
            )

        if not self._is_http_url(clean_url):
            raise VideoDownloadError(
                "视频链接格式无效，必须以 "
                "http:// 或 https:// 开头。"
            )

        if not clean_job_id:
            raise VideoDownloadError(
                "任务 ID 不能为空。"
            )

        task_dir = Path(
            output_dir
        ).expanduser().resolve()

        task_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        safe_job_id = self._safe_filename(
            clean_job_id
        )

        output_template = str(
            task_dir
            / f"{safe_job_id}.%(ext)s"
        )

        self._last_percent = -1

        options = self._build_options(
            output_template=output_template
        )

        self.log(
            "yt-dlp 正在分析视频链接……"
        )

        try:
            with yt_dlp.YoutubeDL(
                options
            ) as ydl:
                info = ydl.extract_info(
                    clean_url,
                    download=True
                )

                info = self._normalize_info(
                    info
                )

                final_path = self._find_downloaded_file(
                    ydl=ydl,
                    info=info,
                    task_dir=task_dir,
                    safe_job_id=safe_job_id
                )

        except yt_dlp.utils.DownloadError as error:
            raise VideoDownloadError(
                self._clean_download_error(error)
            ) from error

        except PermissionError as error:
            raise VideoDownloadError(
                "没有权限写入下载目录："
                f"{task_dir}"
            ) from error

        except OSError as error:
            raise VideoDownloadError(
                f"保存视频文件失败：{error}"
            ) from error

        except Exception as error:
            raise VideoDownloadError(
                f"视频下载发生未知错误：{error}"
            ) from error

        if not final_path.exists():
            raise VideoDownloadError(
                "yt-dlp 已结束，但没有找到下载文件。"
            )

        if final_path.stat().st_size <= 0:
            raise VideoDownloadError(
                "下载得到的文件大小为 0。"
            )

        self.log(
            f"下载文件：{final_path.name}"
        )

        return final_path

    def _build_options(
        self,
        output_template: str,
    ) -> dict[str, Any]:
        """
        构建 yt-dlp 配置。

        优先下载：
            最佳视频 + 最佳音频

        如果无法分别下载：
            使用最佳单文件格式。
        """
        options: dict[str, Any] = {
            # 所有平台统一优先选择 H.264 单文件，并避开 bytevc1。
            # 这个格式对 TikTok 有声下载更稳定，也适合转写用途。
            "format": (
                "b[format_id^=h264]/"
                "b[format_id!*='bytevc1']/"
                "best"
            ),

            # 不使用 yt-dlp 缓存，避免平台格式信息过期。
            "cachedir": False,

            "outtmpl": output_template,

            # 合并时优先使用 mp4。
            "merge_output_format": "mp4",

            # 不允许把播放列表全部下载下来。
            "noplaylist": True,

            # 输出日志交给本程序处理。
            "quiet": True,
            "no_warnings": True,

            # 不输出终端彩色字符。
            "nocolor": True,

            # 文件名安全处理。
            "restrictfilenames": True,

            # 网络重试。
            "retries": 3,
            "fragment_retries": 3,

            # 避免下载直播。
            "wait_for_video": None,

            # 不覆盖已经存在的文件。
            "overwrites": True,

            # 下载进度。
            "progress_hooks": [
                self._progress_hook
            ],

            # 下载完成后确认文件名。
            "postprocessor_hooks": [
                self._postprocessor_hook
            ],

            # 有些网站响应较慢。
            "socket_timeout": 30,

            # 不下载字幕、缩略图等附加内容。
            "writesubtitles": False,
            "writeautomaticsub": False,
            "writethumbnail": False,

            # 不写 info.json。
            "writeinfojson": False,

            # 避免读取用户电脑中的 yt-dlp 配置，
            # 保证本软件行为一致。
            "ignoreconfig": True,
        }

        if self.ffmpeg_location:
            options["ffmpeg_location"] = (
                self.ffmpeg_location
            )

        return options

    def _progress_hook(
        self,
        data: dict[str, Any],
    ) -> None:
        """
        接收 yt-dlp 下载进度。
        """
        status = str(
            data.get("status", "")
        ).strip()

        if status == "downloading":
            percent = self._extract_percent(
                data
            )

            if percent is not None:
                integer_percent = int(percent)

                if (
                    integer_percent
                    != self._last_percent
                    and (
                        integer_percent % 5 == 0
                        or integer_percent >= 99
                    )
                ):
                    self._last_percent = (
                        integer_percent
                    )

                    speed = self._format_speed(
                        data.get("speed")
                    )

                    eta = data.get("eta")

                    message = (
                        f"下载进度："
                        f"{integer_percent}%"
                    )

                    if speed:
                        message += (
                            f"｜速度：{speed}"
                        )

                    if isinstance(
                        eta,
                        (int, float)
                    ):
                        message += (
                            f"｜剩余："
                            f"{int(eta)} 秒"
                        )

                    self.log(message)

            return

        if status == "finished":
            filename = Path(
                str(
                    data.get(
                        "filename",
                        ""
                    )
                )
            ).name

            if filename:
                self.log(
                    f"媒体流下载完成：{filename}"
                )
            else:
                self.log(
                    "媒体流下载完成，"
                    "正在进行合并处理……"
                )

        elif status == "error":
            self.log(
                "yt-dlp 报告下载错误。"
            )

    def _postprocessor_hook(
        self,
        data: dict[str, Any],
    ) -> None:
        """
        接收合并或后处理状态。
        """
        status = str(
            data.get("status", "")
        ).strip()

        postprocessor = str(
            data.get(
                "postprocessor",
                ""
            )
        ).strip()

        if status == "started":
            self.log(
                "正在进行媒体后处理"
                + (
                    f"：{postprocessor}"
                    if postprocessor
                    else "……"
                )
            )

        elif status == "finished":
            self.log(
                "媒体后处理完成。"
            )

    def _normalize_info(
        self,
        info: Any,
    ) -> dict[str, Any]:
        """
        将 yt-dlp 的返回值统一为单个视频信息。

        某些链接即使启用 noplaylist，
        仍可能以 entries 形式返回。
        """
        if not isinstance(info, dict):
            raise VideoDownloadError(
                "yt-dlp 没有返回有效的视频信息。"
            )

        entries = info.get("entries")

        if entries is None:
            return info

        if not isinstance(
            entries,
            (list, tuple)
        ):
            entries = list(entries)

        valid_entries = [
            entry
            for entry in entries
            if isinstance(entry, dict)
        ]

        if not valid_entries:
            raise VideoDownloadError(
                "链接中没有找到可下载的视频。"
            )

        if len(valid_entries) > 1:
            self.log(
                "链接包含多个视频，"
                "本次只处理第一个视频。"
            )

        return valid_entries[0]

    def _find_downloaded_file(
        self,
        ydl: yt_dlp.YoutubeDL,
        info: dict[str, Any],
        task_dir: Path,
        safe_job_id: str,
    ) -> Path:
        """
        根据 yt-dlp 信息和实际目录查找最终文件。

        合并前的 prepare_filename 可能是某个流文件，
        因此还需要检查 requested_downloads 和目录内容。
        """
        candidates: list[Path] = []

        requested_downloads = info.get(
            "requested_downloads",
            []
        )

        if isinstance(
            requested_downloads,
            list
        ):
            for item in requested_downloads:
                if not isinstance(item, dict):
                    continue

                filepath = item.get(
                    "filepath"
                )

                if filepath:
                    candidates.append(
                        Path(str(filepath))
                    )

                filename = item.get(
                    "filename"
                )

                if filename:
                    candidates.append(
                        Path(str(filename))
                    )

        filepath = info.get(
            "filepath"
        )

        if filepath:
            candidates.append(
                Path(str(filepath))
            )

        try:
            prepared_filename = (
                ydl.prepare_filename(info)
            )

            if prepared_filename:
                candidates.append(
                    Path(prepared_filename)
                )

        except Exception:
            pass

        # 如果 yt-dlp 将音视频合并成 mp4，
        # 原始 prepare_filename 可能仍是 webm。
        candidates.extend(
            [
                task_dir
                / f"{safe_job_id}.mp4",

                task_dir
                / f"{safe_job_id}.mkv",

                task_dir
                / f"{safe_job_id}.webm",

                task_dir
                / f"{safe_job_id}.mov",

                task_dir
                / f"{safe_job_id}.m4a",

                task_dir
                / f"{safe_job_id}.mp3",
            ]
        )

        for candidate in candidates:
            resolved = self._resolve_candidate(
                candidate,
                task_dir
            )

            if (
                resolved is not None
                and resolved.exists()
                and resolved.is_file()
                and resolved.stat().st_size > 0
                and not self._is_partial_file(resolved)
            ):
                return resolved

        matching_files = sorted(
            (
                item
                for item in task_dir.glob(
                    f"{safe_job_id}.*"
                )
                if (
                    item.is_file()
                    and item.stat().st_size > 0
                    and not self._is_partial_file(
                        item
                    )
                )
            ),
            key=lambda item: (
                item.stat().st_mtime,
                item.stat().st_size
            ),
            reverse=True
        )

        if matching_files:
            return matching_files[0]

        raise VideoDownloadError(
            "下载完成后无法确定最终媒体文件。"
        )

    @staticmethod
    def _resolve_candidate(
        candidate: Path,
        task_dir: Path,
    ) -> Path | None:
        """
        将候选文件路径转换为绝对路径。
        """
        try:
            candidate = candidate.expanduser()

            if not candidate.is_absolute():
                candidate = (
                    task_dir / candidate
                )

            return candidate.resolve()

        except OSError:
            return None

    @staticmethod
    def _extract_percent(
        data: dict[str, Any],
    ) -> float | None:
        """
        从下载进度中计算百分比。
        """
        downloaded = data.get(
            "downloaded_bytes"
        )

        total = (
            data.get("total_bytes")
            or data.get(
                "total_bytes_estimate"
            )
        )

        if isinstance(
            downloaded,
            (int, float)
        ) and isinstance(
            total,
            (int, float)
        ) and total > 0:
            return min(
                100.0,
                max(
                    0.0,
                    downloaded / total * 100
                )
            )

        percent_text = str(
            data.get(
                "_percent_str",
                ""
            )
        )

        match = re.search(
            r"(\d+(?:\.\d+)?)%",
            percent_text
        )

        if match:
            return float(
                match.group(1)
            )

        return None

    @staticmethod
    def _format_speed(
        speed: Any,
    ) -> str:
        """
        将字节每秒转换为可读速度。
        """
        if not isinstance(
            speed,
            (int, float)
        ):
            return ""

        if speed <= 0:
            return ""

        units = [
            "B/s",
            "KB/s",
            "MB/s",
            "GB/s",
        ]

        value = float(speed)

        for unit in units:
            if value < 1024:
                return (
                    f"{value:.1f} {unit}"
                )

            value /= 1024

        return (
            f"{value:.1f} TB/s"
        )

    @staticmethod
    def _is_http_url(
        value: str,
    ) -> bool:
        """
        判断是否为 HTTP/HTTPS 链接。
        """
        try:
            parsed = urlparse(
                value
            )

            return (
                parsed.scheme
                in ("http", "https")
                and bool(parsed.netloc)
            )

        except ValueError:
            return False

    @staticmethod
    def _safe_filename(
        value: str,
    ) -> str:
        """
        生成安全的任务文件名。
        """
        safe_name = re.sub(
            r"[^A-Za-z0-9_-]+",
            "_",
            value
        ).strip("_")

        return (
            safe_name
            or "video_job"
        )

    @staticmethod
    def _is_partial_file(
        path: Path,
    ) -> bool:
        """
        排除临时和残留文件。
        """
        lower_name = path.name.lower()

        ignored_endings = (
            ".part",
            ".ytdl",
            ".temp",
            ".tmp",
            ".json",
        )

        return lower_name.endswith(
            ignored_endings
        )

    @staticmethod
    def _clean_download_error(
        error: BaseException,
    ) -> str:
        """
        清理 yt-dlp 的错误文本，
        让它适合显示和写入 Google Sheet。
        """
        message = str(error).strip()

        message = re.sub(
            r"\x1b\[[0-9;]*m",
            "",
            message
        )

        message = message.replace(
            "ERROR:",
            ""
        ).strip()

        message = " ".join(
            message.split()
        )

        if not message:
            return (
                "yt-dlp 下载视频失败。"
            )

        maximum_length = 600

        if len(message) > maximum_length:
            message = (
                message[:maximum_length]
                + "..."
            )

        return message

    def log(
        self,
        message: str,
    ) -> None:
        """
        输出日志。
        """
        clean_message = str(
            message or ""
        ).strip()

        if not clean_message:
            return

        try:
            self.log_callback(
                clean_message
            )

        except Exception:
            print(clean_message)


class VideoDownloadError(
    RuntimeError
):
    """
    视频下载失败。
    """

    pass