from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import Callable, Optional


LogCallback = Callable[[str], None]


class AudioExtractor:
    """
    使用 FFmpeg 从视频或媒体文件中提取音频。

    默认输出：
        MP3
        16000 Hz
        单声道
        64 kbps
    """

    def __init__(
        self,
        temp_dir: str | Path,
        log_callback: Optional[LogCallback] = None,
        ffmpeg_path: str | Path | None = None,
        ffprobe_path: str | Path | None = None,
    ) -> None:
        self.temp_dir = Path(
            temp_dir
        ).expanduser().resolve()

        self.temp_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self.log_callback = (
            log_callback
            if log_callback is not None
            else print
        )

        self.ffmpeg_path = self._find_executable(
            custom_path=ffmpeg_path,
            executable_name="ffmpeg"
        )

        self.ffprobe_path = self._find_executable(
            custom_path=ffprobe_path,
            executable_name="ffprobe"
        )

    def extract(
        self,
        video_path: str | Path,
        job_id: str,
        output_dir: str | Path,
    ) -> Path:
        """
        从媒体文件中提取音频。

        参数：
            video_path:
                yt-dlp 下载后的媒体文件。

            job_id:
                当前任务 ID，用于生成音频文件名。

            output_dir:
                当前任务临时目录。

        返回：
            提取后的 MP3 文件路径。
        """
        source_path = Path(
            video_path
        ).expanduser().resolve()

        if not source_path.exists():
            raise AudioExtractionError(
                f"找不到需要提取音频的文件：{source_path}"
            )

        if not source_path.is_file():
            raise AudioExtractionError(
                f"输入路径不是文件：{source_path}"
            )

        if source_path.stat().st_size <= 0:
            raise AudioExtractionError(
                "输入媒体文件大小为 0。"
            )

        clean_job_id = str(
            job_id or ""
        ).strip()

        if not clean_job_id:
            raise AudioExtractionError(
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

        audio_path = (
            task_dir
            / f"{safe_job_id}_audio.mp3"
        )

        self.log("正在检查媒体文件……")

        duration = self.get_duration(
            source_path
        )

        if duration is not None:
            self.log(
                f"媒体时长：{self._format_duration(duration)}"
            )

        self._remove_existing_file(
            audio_path
        )

        command = [
            self.ffmpeg_path,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(source_path),

            # 不保留视频流。
            "-vn",

            # 只选择第一个可用音频流。
            "-map",
            "0:a:0?",

            # 单声道。
            "-ac",
            "1",

            # 16 kHz 采样率。
            "-ar",
            "16000",

            # MP3 编码器。
            "-codec:a",
            "libmp3lame",

            # 控制文件大小。
            "-b:a",
            "64k",

            str(audio_path),
        ]

        self.log("FFmpeg 正在提取音频……")

        self._run_ffmpeg(
            command=command,
            source_path=source_path
        )

        if not audio_path.exists():
            raise AudioExtractionError(
                "FFmpeg 已结束，但没有生成音频文件。"
            )

        if audio_path.stat().st_size <= 0:
            raise AudioExtractionError(
                "FFmpeg 生成的音频文件大小为 0。"
            )

        extracted_duration = self.get_duration(
            audio_path
        )

        if extracted_duration is not None:
            self.log(
                "音频时长："
                f"{self._format_duration(extracted_duration)}"
            )

        size_text = self._format_file_size(
            audio_path.stat().st_size
        )

        self.log(
            f"音频文件：{audio_path.name}"
        )

        self.log(
            f"音频大小：{size_text}"
        )

        return audio_path

    def get_duration(
        self,
        media_path: str | Path,
    ) -> float | None:
        """
        使用 ffprobe 获取媒体时长。

        返回秒数。
        获取失败时返回 None，不中断主流程。
        """
        path = Path(
            media_path
        ).expanduser().resolve()

        if not path.exists():
            return None

        command = [
            self.ffprobe_path,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
                check=False,
                creationflags=self._creation_flags(),
            )

        except (
            OSError,
            subprocess.SubprocessError
        ):
            return None

        if result.returncode != 0:
            return None

        output = str(
            result.stdout or ""
        ).strip()

        try:
            duration = float(output)

        except (
            TypeError,
            ValueError
        ):
            return None

        if duration < 0:
            return None

        return duration

    def test_ffmpeg(self) -> bool:
        """
        检查 FFmpeg 是否可以正常运行。
        """
        command = [
            self.ffmpeg_path,
            "-version",
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
                check=False,
                creationflags=self._creation_flags(),
            )

        except (
            OSError,
            subprocess.SubprocessError
        ):
            return False

        return result.returncode == 0

    def _run_ffmpeg(
        self,
        command: list[str],
        source_path: Path,
    ) -> None:
        """
        运行 FFmpeg 并处理错误。
        """
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=None,
                check=False,
                creationflags=self._creation_flags(),
            )

        except FileNotFoundError as error:
            raise AudioExtractionError(
                "没有找到 FFmpeg。请确认 FFmpeg 已安装，"
                "并已加入系统 PATH。"
            ) from error

        except PermissionError as error:
            raise AudioExtractionError(
                "没有权限运行 FFmpeg。"
            ) from error

        except OSError as error:
            raise AudioExtractionError(
                f"启动 FFmpeg 失败：{error}"
            ) from error

        if result.returncode == 0:
            return

        stderr = self._clean_ffmpeg_error(
            result.stderr
        )

        if self._looks_like_no_audio_error(stderr):
            raise AudioExtractionError(
                "该媒体文件中没有检测到音频轨道。"
            )

        raise AudioExtractionError(
            "FFmpeg 提取音频失败。"
            f"文件：{source_path.name}。"
            f"错误：{stderr}"
        )

    @staticmethod
    def _find_executable(
        custom_path: str | Path | None,
        executable_name: str,
    ) -> str:
        """
        查找 ffmpeg 或 ffprobe 可执行文件。
        """
        if custom_path:
            path = Path(
                custom_path
            ).expanduser().resolve()

            if path.is_dir():
                executable_file = (
                    path
                    / AudioExtractor._platform_executable_name(
                        executable_name
                    )
                )
            else:
                executable_file = path

            if not executable_file.exists():
                raise AudioExtractionError(
                    f"找不到 {executable_name}："
                    f"{executable_file}"
                )

            return str(executable_file)

        found_path = shutil.which(
            executable_name
        )

        if not found_path:
            raise AudioExtractionError(
                f"没有找到 {executable_name}。"
                "请安装 FFmpeg，并将 ffmpeg 和 ffprobe "
                "加入系统 PATH。"
            )

        return found_path

    @staticmethod
    def _platform_executable_name(
        executable_name: str,
    ) -> str:
        """
        Windows 下自动补充 .exe。
        """
        import os

        if os.name == "nt":
            return f"{executable_name}.exe"

        return executable_name

    @staticmethod
    def _safe_filename(
        value: str,
    ) -> str:
        """
        将任务 ID 转换成安全文件名。
        """
        safe_name = re.sub(
            r"[^A-Za-z0-9_-]+",
            "_",
            value
        ).strip("_")

        return (
            safe_name
            or "audio_job"
        )

    @staticmethod
    def _remove_existing_file(
        path: Path,
    ) -> None:
        """
        删除同名旧文件。
        """
        try:
            if path.exists():
                path.unlink()

        except OSError as error:
            raise AudioExtractionError(
                f"无法删除旧音频文件：{error}"
            ) from error

    @staticmethod
    def _clean_ffmpeg_error(
        text: str,
    ) -> str:
        """
        清理 FFmpeg 错误文本。
        """
        clean_text = str(
            text or ""
        ).strip()

        clean_text = re.sub(
            r"\x1b\[[0-9;]*m",
            "",
            clean_text
        )

        lines = [
            line.strip()
            for line in clean_text.splitlines()
            if line.strip()
        ]

        if not lines:
            return "未知 FFmpeg 错误。"

        # 最后几行通常最有价值。
        important_lines = lines[-8:]

        message = " | ".join(
            important_lines
        )

        maximum_length = 800

        if len(message) > maximum_length:
            message = (
                message[:maximum_length]
                + "..."
            )

        return message

    @staticmethod
    def _looks_like_no_audio_error(
        message: str,
    ) -> bool:
        """
        判断 FFmpeg 错误是否属于没有音频轨道。
        """
        lower_message = str(
            message or ""
        ).lower()

        keywords = (
            "matches no streams",
            "does not contain any stream",
            "stream map",
            "audio stream",
            "no audio",
        )

        return any(
            keyword in lower_message
            for keyword in keywords
        )

    @staticmethod
    def _format_duration(
        seconds: float,
    ) -> str:
        """
        将秒数转换为时分秒。
        """
        total_seconds = max(
            0,
            int(round(seconds))
        )

        hours, remainder = divmod(
            total_seconds,
            3600
        )

        minutes, seconds_part = divmod(
            remainder,
            60
        )

        if hours > 0:
            return (
                f"{hours:02d}:"
                f"{minutes:02d}:"
                f"{seconds_part:02d}"
            )

        return (
            f"{minutes:02d}:"
            f"{seconds_part:02d}"
        )

    @staticmethod
    def _format_file_size(
        size_bytes: int,
    ) -> str:
        """
        将字节数转换为可读大小。
        """
        units = (
            "B",
            "KB",
            "MB",
            "GB",
        )

        value = float(
            max(0, size_bytes)
        )

        for unit in units:
            if value < 1024:
                return f"{value:.1f} {unit}"

            value /= 1024

        return f"{value:.1f} TB"

    @staticmethod
    def _creation_flags() -> int:
        """
        Windows 下运行 FFmpeg 时隐藏额外命令行窗口。
        """
        import os

        if os.name != "nt":
            return 0

        return getattr(
            subprocess,
            "CREATE_NO_WINDOW",
            0
        )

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


class AudioExtractionError(
    RuntimeError
):
    """
    FFmpeg 音频提取失败。
    """

    pass