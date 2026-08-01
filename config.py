from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

APP_NAME = "Video AI Studio V1.1"
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CONFIG_FILE = DATA_DIR / "config.json"
DEFAULT_TEMP_DIR = BASE_DIR / "temp"


@dataclass
class AppConfig:
    groq_api_key: str = ""
    apps_script_url: str = ""
    google_sheet_url: str = ""
    temp_dir: str = str(DEFAULT_TEMP_DIR)
    max_jobs_per_run: int = 10
    batch_interval_seconds: int = 30
    request_timeout: int = 120

    def validate(self, require_apps_script: bool = True) -> list[str]:
        errors: list[str] = []
        if not self.groq_api_key.strip():
            errors.append("Groq API Key 不能为空。")
        if require_apps_script:
            url = self.apps_script_url.strip()
            if not url:
                errors.append("Apps Script URL 不能为空。")
            elif "script.google.com/macros/s/" not in url or not url.rstrip().endswith("/exec"):
                errors.append("Apps Script URL 应是以 /exec 结尾的 Web App 部署链接。")
        if self.max_jobs_per_run < 1:
            errors.append("每批处理数量必须大于 0。")
        if self.batch_interval_seconds < 0:
            errors.append("批次间隔不能小于 0 秒。")
        if self.request_timeout < 1:
            errors.append("请求超时时间必须大于 0。")
        return errors

    def get_temp_path(self) -> Path:
        path = Path(os.path.expandvars(os.path.expanduser(self.temp_dir)))
        if not path.is_absolute():
            path = BASE_DIR / path
        path = path.resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path


class ConfigManager:
    def __init__(self, config_file: Path = CONFIG_FILE) -> None:
        self.config_file = config_file
        self.config_file.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> AppConfig:
        if not self.config_file.exists():
            config = AppConfig()
            self.save(config)
            return config
        try:
            with self.config_file.open("r", encoding="utf-8") as file:
                data: dict[str, Any] = json.load(file)
            return AppConfig(
                groq_api_key=str(data.get("groq_api_key", "")).strip(),
                apps_script_url=str(data.get("apps_script_url", "")).strip(),
                google_sheet_url=str(data.get("google_sheet_url", "")).strip(),
                temp_dir=str(data.get("temp_dir", DEFAULT_TEMP_DIR)).strip(),
                max_jobs_per_run=self._positive_int(data.get("max_jobs_per_run", 10), 10),
                batch_interval_seconds=self._non_negative_int(data.get("batch_interval_seconds", 30), 30),
                request_timeout=self._positive_int(data.get("request_timeout", 120), 120),
            )
        except (json.JSONDecodeError, OSError, TypeError, ValueError) as error:
            raise RuntimeError(f"读取配置文件失败：{error}") from error

    def save(self, config: AppConfig) -> None:
        try:
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            with self.config_file.open("w", encoding="utf-8") as file:
                json.dump(asdict(config), file, ensure_ascii=False, indent=2)
        except OSError as error:
            raise RuntimeError(f"保存配置文件失败：{error}") from error

    @staticmethod
    def _positive_int(value: Any, default: int) -> int:
        try:
            number = int(value)
            return number if number > 0 else default
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _non_negative_int(value: Any, default: int) -> int:
        try:
            number = int(value)
            return number if number >= 0 else default
        except (TypeError, ValueError):
            return default


def load_config() -> AppConfig:
    return ConfigManager().load()


def save_config(config: AppConfig) -> None:
    ConfigManager().save(config)
