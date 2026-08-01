from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Optional


try:
    from groq import Groq
except ImportError as error:
    raise ImportError(
        "没有安装 Groq Python SDK。\n"
        "请运行：python -m pip install -U groq"
    ) from error


LogCallback = Callable[[str], None]


class GroqTranscriber:
    """
    使用 Groq Whisper 将音频转写成原始语言文字。

    本模块只负责转写，不负责翻译。

    默认模型：
        whisper-large-v3-turbo

    返回：
        {
            "text": "转写原文",
            "language": "tl"
        }
    """

    SUPPORTED_AUDIO_EXTENSIONS = {
        ".flac",
        ".mp3",
        ".mp4",
        ".mpeg",
        ".mpga",
        ".m4a",
        ".ogg",
        ".wav",
        ".webm",
    }

    def __init__(
        self,
        api_key: str,
        timeout: int = 120,
        log_callback: Optional[LogCallback] = None,
        model: str = "whisper-large-v3-turbo",
        max_file_size_mb: int = 25,
    ) -> None:
        self.api_key = str(
            api_key or ""
        ).strip()

        if not self.api_key:
            raise ValueError(
                "Groq API Key 不能为空。"
            )

        self.timeout = self._positive_int(
            timeout,
            default=120
        )

        self.model = str(
            model or "whisper-large-v3-turbo"
        ).strip()

        if not self.model:
            raise ValueError(
                "Groq Whisper 模型名称不能为空。"
            )

        self.max_file_size_mb = self._positive_int(
            max_file_size_mb,
            default=25
        )

        self.log_callback = (
            log_callback
            if log_callback is not None
            else print
        )

        try:
            self.client = Groq(
                api_key=self.api_key,
                timeout=float(self.timeout),
                max_retries=2,
            )

        except Exception as error:
            raise GroqTranscriptionError(
                f"创建 Groq 客户端失败：{error}"
            ) from error

    def transcribe(
        self,
        audio_path: str | Path,
    ) -> dict[str, str]:
        """
        转写一个音频文件。

        参数：
            audio_path:
                FFmpeg 提取后的音频文件路径。

        返回：
            {
                "text": "原始语言转写文本",
                "language": "tl"
            }
        """
        path = Path(
            audio_path
        ).expanduser().resolve()

        self._validate_audio_file(path)

        file_size = path.stat().st_size

        self.log(
            f"准备上传音频：{path.name}"
        )

        self.log(
            "音频大小："
            f"{self._format_file_size(file_size)}"
        )

        self.log(
            f"转写模型：{self.model}"
        )

        try:
            with path.open(
                "rb"
            ) as audio_file:
                response = (
                    self.client
                    .audio
                    .transcriptions
                    .create(
                        file=(
                            path.name,
                            audio_file,
                        ),
                        model=self.model,

                        # verbose_json 用于取得 language。
                        response_format="verbose_json",

                        # 0 更适合稳定的语音转写。
                        temperature=0.0,
                    )
                )

        except FileNotFoundError as error:
            raise GroqTranscriptionError(
                f"上传时找不到音频文件：{path}"
            ) from error

        except PermissionError as error:
            raise GroqTranscriptionError(
                f"没有权限读取音频文件：{path}"
            ) from error

        except Exception as error:
            raise GroqTranscriptionError(
                self._format_api_error(error)
            ) from error

        result = self._parse_response(
            response
        )

        text = result["text"]
        language = result["language"]

        if not text:
            raise GroqTranscriptionError(
                "Groq 返回的转写文本为空。"
            )

        self.log(
            "Groq 转写完成。"
        )

        self.log(
            "识别语言："
            f"{language or '未知'}"
        )

        self.log(
            f"原文字符数：{len(text)}"
        )

        return result

    def test_connection(self) -> bool:
        """
        简单检查 API Key 格式。

        真正调用转写接口需要音频文件，
        因此这里只做基础检查。
        """
        return bool(
            self.api_key
            and len(self.api_key) >= 10
        )

    def _validate_audio_file(
        self,
        path: Path,
    ) -> None:
        """
        检查上传文件是否合法。
        """
        if not path.exists():
            raise GroqTranscriptionError(
                f"找不到音频文件：{path}"
            )

        if not path.is_file():
            raise GroqTranscriptionError(
                f"音频路径不是文件：{path}"
            )

        file_size = path.stat().st_size

        if file_size <= 0:
            raise GroqTranscriptionError(
                "音频文件大小为 0。"
            )

        extension = path.suffix.lower()

        if (
            extension
            not in self.SUPPORTED_AUDIO_EXTENSIONS
        ):
            supported = ", ".join(
                sorted(
                    self.SUPPORTED_AUDIO_EXTENSIONS
                )
            )

            raise GroqTranscriptionError(
                "Groq 不支持这个音频格式："
                f"{extension or '无扩展名'}。"
                f"支持格式：{supported}"
            )

        maximum_bytes = (
            self.max_file_size_mb
            * 1024
            * 1024
        )

        if file_size > maximum_bytes:
            raise GroqTranscriptionError(
                "音频文件超过当前上传限制。"
                f"文件大小："
                f"{self._format_file_size(file_size)}；"
                f"限制：{self.max_file_size_mb} MB。"
                "后续需要增加音频分段处理。"
            )

    def _parse_response(
        self,
        response: Any,
    ) -> dict[str, str]:
        """
        兼容 Groq SDK 对象或字典形式的响应。
        """
        text = ""
        language = ""

        if isinstance(response, dict):
            text = str(
                response.get(
                    "text",
                    ""
                )
                or ""
            ).strip()

            language = str(
                response.get(
                    "language",
                    ""
                )
                or ""
            ).strip()

        else:
            text = str(
                getattr(
                    response,
                    "text",
                    ""
                )
                or ""
            ).strip()

            language = str(
                getattr(
                    response,
                    "language",
                    ""
                )
                or ""
            ).strip()

            # 某些 SDK 对象可以转换为字典。
            if (
                not language
                and hasattr(
                    response,
                    "model_dump"
                )
            ):
                try:
                    response_dict = (
                        response.model_dump()
                    )

                    if isinstance(
                        response_dict,
                        dict
                    ):
                        language = str(
                            response_dict.get(
                                "language",
                                ""
                            )
                            or ""
                        ).strip()

                except Exception:
                    pass

        return {
            "text": text,
            "language": language,
        }

    @staticmethod
    def _format_api_error(
        error: BaseException,
    ) -> str:
        """
        将 Groq SDK 异常转换为易读信息。
        """
        error_type = type(
            error
        ).__name__

        message = str(
            error or ""
        ).strip()

        clean_message = " ".join(
            message.split()
        )

        lower_message = clean_message.lower()

        if (
            "401" in lower_message
            or "authentication" in lower_message
            or "invalid api key" in lower_message
        ):
            return (
                "Groq API Key 无效或已失效，"
                "请检查配置中的 API Key。"
            )

        if (
            "403" in lower_message
            or "permission" in lower_message
        ):
            return (
                "Groq 拒绝了请求，"
                "请检查账号权限和模型权限。"
            )

        if (
            "413" in lower_message
            or "too large" in lower_message
            or "file size" in lower_message
        ):
            return (
                "上传到 Groq 的音频文件过大。"
            )

        if (
            "429" in lower_message
            or "rate limit" in lower_message
            or "quota" in lower_message
        ):
            return (
                "Groq 请求次数或额度已达到限制，"
                "请稍后重试或检查账号额度。"
            )

        if (
            "timeout" in lower_message
            or "timed out" in lower_message
        ):
            return (
                "连接 Groq 超时，"
                "请检查网络后重试。"
            )

        if (
            "connection" in lower_message
            or "network" in lower_message
        ):
            return (
                "无法连接 Groq，"
                "请检查网络连接。"
            )

        if (
            "model" in lower_message
            and (
                "not found" in lower_message
                or "does not exist" in lower_message
                or "decommissioned" in lower_message
            )
        ):
            return (
                "当前 Groq Whisper 模型不可用："
                f"{clean_message}"
            )

        if clean_message:
            maximum_length = 700

            if (
                len(clean_message)
                > maximum_length
            ):
                clean_message = (
                    clean_message[
                        :maximum_length
                    ]
                    + "..."
                )

            return (
                "Groq 转写请求失败："
                f"{clean_message}"
            )

        return (
            "Groq 转写请求失败："
            f"{error_type}"
        )

    @staticmethod
    def _positive_int(
        value: Any,
        default: int,
    ) -> int:
        """
        转换为正整数。
        """
        try:
            number = int(value)

        except (
            TypeError,
            ValueError
        ):
            return default

        if number < 1:
            return default

        return number

    @staticmethod
    def _format_file_size(
        size_bytes: int,
    ) -> str:
        """
        将字节转换为易读大小。
        """
        units = (
            "B",
            "KB",
            "MB",
            "GB",
        )

        value = float(
            max(
                0,
                size_bytes
            )
        )

        for unit in units:
            if value < 1024:
                return (
                    f"{value:.1f} {unit}"
                )

            value /= 1024

        return f"{value:.1f} TB"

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


class GroqTranscriptionError(
    RuntimeError
):
    """
    Groq 语音转写失败。
    """

    pass