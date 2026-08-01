from __future__ import annotations

from typing import Any

import requests


class AppsScriptAPI:
    """
    Apps Script Web App API 客户端。
    """

    def __init__(
        self,
        url: str,
        timeout: int = 60
    ) -> None:
        self.url = str(url or "").strip()
        self.timeout = int(timeout)

        if not self.url:
            raise ValueError(
                "Apps Script URL 不能为空。"
            )

        if not self.url.startswith(
            ("http://", "https://")
        ):
            raise ValueError(
                "Apps Script URL 必须以 "
                "http:// 或 https:// 开头。"
            )

        if self.timeout < 1:
            raise ValueError(
                "请求超时时间必须大于 0。"
            )

        self.session = requests.Session()

        self.session.headers.update(
            {
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "VideoAIStudio/1.0"
            }
        )

    def get_jobs(
        self,
        status: str = "Waiting",
        limit: int = 10
    ) -> list[dict[str, Any]]:
        """
        获取指定状态的任务。

        Apps Script 请求示例：

        {
            "action": "get_jobs",
            "status": "Waiting",
            "limit": 10
        }

        期望返回：

        {
            "success": true,
            "jobs": [
                {
                    "id": "job_001",
                    "url": "https://...",
                    "status": "Waiting",
                    "platform": "Facebook"
                }
            ]
        }
        """
        clean_status = str(
            status or "Waiting"
        ).strip()

        try:
            clean_limit = int(limit)

        except (
            TypeError,
            ValueError
        ):
            clean_limit = 10

        if clean_limit < 1:
            clean_limit = 1

        payload = {
            "action": "get_jobs",
            "status": clean_status,
            "limit": clean_limit
        }

        response_data = self._post(
            payload
        )

        jobs = response_data.get(
            "jobs",
            []
        )

        if jobs is None:
            return []

        if not isinstance(jobs, list):
            raise AppsScriptAPIError(
                "Apps Script 返回的 jobs 不是列表。"
            )

        valid_jobs: list[dict[str, Any]] = []

        for item in jobs:
            if isinstance(item, dict):
                valid_jobs.append(item)

        return valid_jobs

    def count_waiting_jobs(self) -> int:
        """统计 Google Sheet 中全部 Waiting 任务数量。"""
        response_data = self._post({"action": "count_jobs"})
        try:
            total = int(response_data.get("total", 0))
        except (TypeError, ValueError) as error:
            raise AppsScriptAPIError("Apps Script 返回的任务总数无效。") from error
        return max(0, total)

    def update_job(
        self,
        job_id: str,
        status: str,
        transcript: str | None = None,
        language: str | None = None,
        error_message: str = ""
    ) -> dict[str, Any]:
        """
        更新任务状态和处理结果。

        Apps Script 请求示例：

        {
            "action": "update_job",
            "id": "job_001",
            "status": "Completed",
            "transcript": "转写原文",
            "language": "fil",
            "errorMessage": ""
        }
        """
        clean_job_id = str(
            job_id or ""
        ).strip()

        clean_status = str(
            status or ""
        ).strip()

        if not clean_job_id:
            raise ValueError(
                "更新任务时，ID 不能为空。"
            )

        if not clean_status:
            raise ValueError(
                "更新任务时，Status 不能为空。"
            )

        payload: dict[str, Any] = {
            "action": "update_job",
            "id": clean_job_id,
            "status": clean_status,
            "errorMessage": str(
                error_message or ""
            ).strip()
        }

        if transcript is not None:
            payload["transcript"] = str(
                transcript
            )

        if language is not None:
            payload["language"] = str(
                language
            ).strip()

        return self._post(
            payload
        )

    def test_connection(self) -> dict[str, Any]:
        """
        测试 Apps Script 是否能够正常连接。

        Apps Script 需要支持：

        {
            "action": "ping"
        }

        返回示例：

        {
            "success": true,
            "message": "pong"
        }
        """
        payload = {
            "action": "ping"
        }

        return self._post(
            payload
        )

    def _post(
        self,
        payload: dict[str, Any]
    ) -> dict[str, Any]:
        """
        向 Apps Script 发送 POST JSON 请求。
        """
        try:
            response = self.session.post(
                self.url,
                json=payload,
                timeout=self.timeout,
                allow_redirects=True
            )

        except requests.Timeout as error:
            raise AppsScriptAPIError(
                f"连接 Apps Script 超时，"
                f"超过 {self.timeout} 秒。"
            ) from error

        except requests.ConnectionError as error:
            raise AppsScriptAPIError(
                "无法连接 Apps Script，"
                "请检查网络和部署 URL。"
            ) from error

        except requests.RequestException as error:
            raise AppsScriptAPIError(
                f"请求 Apps Script 失败：{error}"
            ) from error

        if not response.ok:
            response_text = self._shorten_text(
                response.text
            )

            raise AppsScriptAPIError(
                "Apps Script HTTP 请求失败。"
                f"状态码：{response.status_code}。"
                f"返回内容：{response_text}"
            )

        try:
            response_data = response.json()

        except ValueError as error:
            response_text = self._shorten_text(
                response.text
            )

            raise AppsScriptAPIError(
                "Apps Script 返回的不是有效 JSON。"
                f"返回内容：{response_text}"
            ) from error

        if not isinstance(
            response_data,
            dict
        ):
            raise AppsScriptAPIError(
                "Apps Script 返回的 JSON "
                "不是对象格式。"
            )

        success = response_data.get(
            "success",
            False
        )

        if success is not True:
            message = str(
                response_data.get(
                    "message",
                    "Apps Script 执行失败。"
                )
            ).strip()

            error_code = str(
                response_data.get(
                    "errorCode",
                    ""
                )
            ).strip()

            if error_code:
                raise AppsScriptAPIError(
                    f"{message} "
                    f"错误代码：{error_code}"
                )

            raise AppsScriptAPIError(
                message
            )

        return response_data

    @staticmethod
    def _shorten_text(
        text: str,
        maximum_length: int = 500
    ) -> str:
        """
        缩短服务器返回的长文本。
        """
        clean_text = str(
            text or ""
        ).strip()

        clean_text = clean_text.replace(
            "\n",
            " "
        )

        if len(clean_text) <= maximum_length:
            return clean_text

        return (
            clean_text[:maximum_length]
            + "..."
        )


class AppsScriptAPIError(RuntimeError):
    """
    Apps Script API 请求或响应错误。
    """

    pass