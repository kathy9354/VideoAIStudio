from __future__ import annotations

import math
import shutil
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from config import AppConfig


LogCallback = Callable[[str], None]


@dataclass
class TaskSummary:
    """本次任务处理结果统计。"""

    total: int = 0
    completed: int = 0
    failed: int = 0
    skipped: int = 0
    total_batches: int = 0
    completed_batches: int = 0


@dataclass
class Job:
    """从 Apps Script 获取的视频任务。"""

    job_id: str
    url: str
    status: str = "Waiting"
    platform: str = ""

    @classmethod
    def from_dict(cls, data: dict) -> "Job":
        """将 Apps Script 返回的数据转换成 Job 对象。"""
        return cls(
            job_id=str(data.get("id", "")).strip(),
            url=str(data.get("url", "")).strip(),
            status=str(data.get("status", "Waiting")).strip(),
            platform=str(data.get("platform", "")).strip(),
        )

    def validate(self) -> list[str]:
        """检查任务内容是否有效。"""
        errors: list[str] = []

        if not self.job_id:
            errors.append("任务缺少 ID。")

        if not self.url:
            errors.append("任务缺少视频链接。")

        if self.status.lower() != "waiting":
            errors.append(f"任务状态不是 Waiting：{self.status}")

        return errors


class TaskWorker:
    """Video AI Studio 核心任务处理器。"""

    def __init__(
        self,
        config: AppConfig,
        log_callback: Optional[LogCallback] = None,
    ) -> None:
        self.config = config
        self.log_callback = log_callback if log_callback is not None else print
        self._stop_event = threading.Event()

        self.api = self._create_api_client()
        self.downloader = self._create_downloader()
        self.audio_extractor = self._create_audio_extractor()
        self.transcriber = self._create_transcriber()

    def _create_api_client(self):
        """创建 Apps Script API 客户端。"""
        try:
            from apps_script_api import AppsScriptAPI

            return AppsScriptAPI(
                url=self.config.apps_script_url,
                timeout=self.config.request_timeout,
            )
        except ImportError as error:
            raise RuntimeError(
                "没有找到 apps_script_api.py，请先创建 Apps Script 通信模块。"
            ) from error

    def _create_downloader(self):
        """创建视频下载器。"""
        try:
            from downloader import VideoDownloader

            ffmpeg_dir = Path(__file__).resolve().parent / "ffmpeg"

            return VideoDownloader(
                temp_dir=self.config.get_temp_path(),
                log_callback=self.log,
                ffmpeg_location=(
                    ffmpeg_dir
                    if (ffmpeg_dir / "ffmpeg.exe").exists()
                    else None
                ),
            )
        except ImportError as error:
            raise RuntimeError(
                "没有找到 downloader.py，请先创建视频下载模块。"
            ) from error

    def _create_audio_extractor(self):
        """创建 FFmpeg 音频提取器。"""
        try:
            from audio_extractor import AudioExtractor

            ffmpeg_dir = Path(__file__).resolve().parent / "ffmpeg"
            ffmpeg_path = ffmpeg_dir / "ffmpeg.exe"
            ffprobe_path = ffmpeg_dir / "ffprobe.exe"

            return AudioExtractor(
                temp_dir=self.config.get_temp_path(),
                log_callback=self.log,
                ffmpeg_path=ffmpeg_path if ffmpeg_path.exists() else None,
                ffprobe_path=ffprobe_path if ffprobe_path.exists() else None,
            )
        except ImportError as error:
            raise RuntimeError(
                "没有找到 audio_extractor.py，请先创建 FFmpeg 音频提取模块。"
            ) from error

    def _create_transcriber(self):
        """创建 Groq 转写器。"""
        try:
            from groq_transcriber import GroqTranscriber

            return GroqTranscriber(
                api_key=self.config.groq_api_key,
                timeout=self.config.request_timeout,
                log_callback=self.log,
            )
        except ImportError as error:
            raise RuntimeError(
                "没有找到 groq_transcriber.py，请先创建 Groq 转写模块。"
            ) from error

    def run(self) -> TaskSummary:
        """
        兼容旧调用：默认只处理一批任务。

        新的“处理全部批次”按钮应调用 run_all_batches()。
        """
        self._stop_event.clear()
        return self.run_single_batch()

    def run_all_batches(self) -> TaskSummary:
        """统计全部 Waiting 任务，并自动分批处理到为空。"""
        self._stop_event.clear()

        total_summary = TaskSummary()

        batch_size = max(1, int(self.config.max_jobs_per_run))
        interval_seconds = max(
            0,
            int(getattr(self.config, "batch_interval_seconds", 30)),
        )

        self.log("正在统计全部 Waiting 任务……")
        initial_total = self.api.count_waiting_jobs()

        total_batches = (
            math.ceil(initial_total / batch_size)
            if initial_total > 0
            else 0
        )

        total_summary.total = initial_total
        total_summary.total_batches = total_batches

        self.log(f"检测到 {initial_total} 条 Waiting 任务。")
        self.log(f"每批处理 {batch_size} 条，预计共 {total_batches} 批。")

        if initial_total == 0:
            self.log("当前没有 Waiting 任务。")
            return total_summary

        processed_count = 0
        batch_number = 0

        while not self.is_stop_requested():
            current_waiting = self.api.count_waiting_jobs()

            if current_waiting <= 0:
                self.log("没有更多 Waiting 任务，全部处理完成。")
                break

            batch_number += 1

            # 如果处理过程中又新增了 Waiting 任务，动态扩展预计批次数。
            dynamic_total_batches = math.ceil(
                (processed_count + current_waiting) / batch_size
            )
            if dynamic_total_batches > total_summary.total_batches:
                total_summary.total_batches = dynamic_total_batches

            self.log("")
            self.log("=" * 45)
            self.log(
                f"开始处理第 {batch_number}/"
                f"{total_summary.total_batches} 批"
            )
            self.log(
                f"本批最多 {batch_size} 条，"
                f"当前剩余 {current_waiting} 条。"
            )
            self.log("=" * 45)

            batch_summary = self.run_single_batch(limit=batch_size)

            total_summary.completed += batch_summary.completed
            total_summary.failed += batch_summary.failed
            total_summary.skipped += batch_summary.skipped
            total_summary.completed_batches = batch_number

            batch_processed = (
                batch_summary.completed
                + batch_summary.failed
                + batch_summary.skipped
            )
            processed_count += batch_processed

            self.log(f"第 {batch_number} 批完成。")
            self.log(f"总体进度：{processed_count}/{initial_total}")
            self.log(
                f"成功：{total_summary.completed}，"
                f"失败：{total_summary.failed}，"
                f"跳过：{total_summary.skipped}"
            )

            if self.is_stop_requested():
                break

            remaining = self.api.count_waiting_jobs()

            if remaining <= 0:
                self.log("所有 Waiting 任务已处理完。")
                break

            # 防止某一批没有任何任务被实际处理时陷入无限循环。
            if batch_processed <= 0:
                self.log(
                    "本批没有实际处理任何任务，为避免无限循环，已停止。"
                )
                break

            self.log(f"当前仍有 {remaining} 条 Waiting。")
            self.log(f"{interval_seconds} 秒后开始下一批。")

            for seconds_left in range(interval_seconds, 0, -1):
                if self.is_stop_requested():
                    break

                if seconds_left % 10 == 0 or seconds_left <= 5:
                    self.log(f"{seconds_left} 秒后读取下一批……")

                # 使用 Event.wait，点击停止后不必等满 1 秒。
                if self._stop_event.wait(1):
                    break

        self.log("")
        self.log("全部批次处理结束：")
        self.log(f"初始待处理：{initial_total}")
        self.log(f"成功：{total_summary.completed}")
        self.log(f"失败：{total_summary.failed}")
        self.log(f"跳过：{total_summary.skipped}")
        self.log(
            f"已处理批次：{total_summary.completed_batches}/"
            f"{total_summary.total_batches}"
        )

        return total_summary

    def run_single_batch(
        self,
        limit: int | None = None,
    ) -> TaskSummary:
        """获取并处理一批 Waiting 任务。"""
        summary = TaskSummary()

        self.log("正在连接 Apps Script……")

        batch_limit = (
            int(limit)
            if limit is not None
            else int(self.config.max_jobs_per_run)
        )
        batch_limit = max(1, batch_limit)

        raw_jobs = self.api.get_jobs(
            status="Waiting",
            limit=batch_limit,
        )

        if not raw_jobs:
            self.log("当前没有 Waiting 任务。")
            return summary

        jobs = [Job.from_dict(item) for item in raw_jobs]
        summary.total = len(jobs)

        self.log(f"本批获取到 {summary.total} 条任务。")

        for index, job in enumerate(jobs, start=1):
            if self.is_stop_requested():
                self.log("收到停止指令，本批处理已停止。")
                break

            self.log("")
            self.log(f"开始处理第 {index}/{summary.total} 条任务。")
            self.log(f"任务 ID：{job.job_id}")
            self.log(f"视频链接：{job.url}")

            validation_errors = job.validate()

            if validation_errors:
                summary.skipped += 1
                error_message = "；".join(validation_errors)

                self.log(f"任务无效，已跳过：{error_message}")

                if job.job_id:
                    self._safe_update_job(
                        job_id=job.job_id,
                        status="Failed",
                        error_message=error_message,
                    )

                continue

            try:
                self.process_job(job)
                summary.completed += 1

            except StopRequested:
                self.log("任务在处理中被停止。")
                self._safe_update_job(
                    job_id=job.job_id,
                    status="Waiting",
                    error_message="用户停止处理",
                )
                break

            except Exception as error:
                summary.failed += 1
                error_message = self._format_error(error)

                self.log(f"任务处理失败：{error_message}")
                self._safe_update_job(
                    job_id=job.job_id,
                    status="Failed",
                    error_message=error_message,
                )

        self.log("")
        self.log(
            "本批处理结束："
            f"成功 {summary.completed} 条，"
            f"失败 {summary.failed} 条，"
            f"跳过 {summary.skipped} 条。"
        )

        return summary

    def process_job(self, job: Job) -> None:
        """处理一条视频任务。"""
        task_dir = (
            self.config.get_temp_path()
            / self._safe_folder_name(job.job_id)
        )
        task_dir.mkdir(parents=True, exist_ok=True)

        try:
            self._check_stop()

            self._update_status(job.job_id, "Downloading")
            self.log("正在下载视频……")

            video_path = Path(
                self.downloader.download(
                    url=job.url,
                    job_id=job.job_id,
                    output_dir=task_dir,
                )
            )

            if not video_path.exists():
                raise RuntimeError(
                    f"视频下载完成后未找到文件：{video_path}"
                )

            self.log(f"视频下载完成：{video_path.name}")
            self._check_stop()

            self._update_status(job.job_id, "Extracting")
            self.log("正在提取音频……")

            audio_path = Path(
                self.audio_extractor.extract(
                    video_path=video_path,
                    job_id=job.job_id,
                    output_dir=task_dir,
                )
            )

            if not audio_path.exists():
                raise RuntimeError(
                    f"音频提取完成后未找到文件：{audio_path}"
                )

            self.log(f"音频提取完成：{audio_path.name}")
            self._check_stop()

            self._update_status(job.job_id, "Transcribing")
            self.log("正在使用 Groq Whisper 转写……")

            result = self.transcriber.transcribe(audio_path=audio_path)

            transcript = str(result.get("text", "")).strip()
            language = str(result.get("language", "")).strip()

            if not transcript:
                raise RuntimeError("Groq 返回的转写原文为空。")

            self._check_stop()

            update_result = self.api.update_job(
                job_id=job.job_id,
                status="Completed",
                transcript=transcript,
                language=language,
                error_message="",
            )

            self.log(f"转写完成，识别语言：{language or '未知'}")

            # 如果 Apps Script 返回了行号，记录出来，方便确认写入位置。
            if isinstance(update_result, dict) and update_result.get("row"):
                self.log(
                    f"结果已写回 Google Sheet 第 "
                    f"{update_result.get('row')} 行。"
                )
            else:
                self.log("结果已写回 Google Sheet。")

        finally:
            self._cleanup_task_files(task_dir)

    def stop(self) -> None:
        """请求停止处理，当前步骤结束后停止。"""
        self._stop_event.set()
        self.log("正在请求停止，请稍候……")

    def is_stop_requested(self) -> bool:
        """判断是否收到停止请求。"""
        return self._stop_event.is_set()

    def _check_stop(self) -> None:
        """在任务执行的安全节点检查停止状态。"""
        if self.is_stop_requested():
            raise StopRequested()

    def _update_status(self, job_id: str, status: str) -> None:
        """仅更新任务状态。"""
        self.api.update_job(
            job_id=job_id,
            status=status,
            transcript=None,
            language=None,
            error_message="",
        )
        self.log(f"状态已更新：{status}")

    def _safe_update_job(
        self,
        job_id: str,
        status: str,
        error_message: str,
    ) -> None:
        """尝试更新失败状态；写回失败也不阻断后续任务。"""
        try:
            self.api.update_job(
                job_id=job_id,
                status=status,
                transcript=None,
                language=None,
                error_message=error_message,
            )
        except Exception as update_error:
            self.log(
                "写回失败状态时再次发生错误："
                f"{update_error}"
            )

    def _cleanup_task_files(self, task_dir: Path) -> None:
        """删除当前任务产生的临时文件。"""
        try:
            if task_dir.exists():
                shutil.rmtree(task_dir)
                self.log("临时文件已清理。")
        except OSError as error:
            self.log(f"临时文件清理失败：{error}")

    @staticmethod
    def _safe_folder_name(value: str) -> str:
        """将任务 ID 转换成安全的文件夹名称。"""
        safe_characters: list[str] = []

        for character in value:
            if character.isalnum() or character in ("-", "_"):
                safe_characters.append(character)
            else:
                safe_characters.append("_")

        safe_name = "".join(safe_characters).strip("_")
        return safe_name or "unknown_job"

    @staticmethod
    def _format_error(error: BaseException) -> str:
        """将异常转换成适合写入表格的简短错误信息。"""
        error_text = str(error).strip() or type(error).__name__
        error_text = error_text.replace("\n", " ")

        maximum_length = 500
        if len(error_text) > maximum_length:
            error_text = error_text[:maximum_length] + "..."

        return error_text

    def log(self, message: str) -> None:
        """输出日志。"""
        try:
            self.log_callback(str(message))
        except Exception:
            print(message)


class StopRequested(Exception):
    """用户主动停止任务时使用的内部异常。"""

    pass
