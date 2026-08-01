from __future__ import annotations

import queue
import shutil
import threading
import traceback
import uuid
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageSequence, ImageTk

from config import APP_NAME, AppConfig, ConfigManager

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
CAT_GIF = ASSETS_DIR / "cat_yarn.gif"
FFMPEG_DIR = ROOT / "ffmpeg"

WINDOW_BG = "#EAF7EE"
HEADER_BG = "#DDF2E4"
CARD_BG = "#F8FCF9"
INPUT_BG = "#FFFFFF"
PRIMARY = "#62AE78"
PRIMARY_HOVER = "#4F9965"
SECONDARY = "#D8EFE0"
SECONDARY_HOVER = "#C5E5D0"
TEXT = "#20352A"
MUTED = "#708078"
BORDER = "#CFE3D5"
DANGER = "#D96C6C"


class AnimatedGif:
    def __init__(self, label: ctk.CTkLabel, path: Path, size: tuple[int, int] = (120, 120)) -> None:
        self.label = label
        self.frames: list[ImageTk.PhotoImage] = []
        self.delays: list[int] = []
        self.index = 0
        self.running = True
        if not path.exists():
            label.configure(text="")
            return
        try:
            image = Image.open(path)
            for frame in ImageSequence.Iterator(image):
                item = frame.convert("RGBA")
                item.thumbnail(size, Image.Resampling.LANCZOS)
                self.frames.append(ImageTk.PhotoImage(item.copy()))
                self.delays.append(max(40, int(frame.info.get("duration", 80))))
            self._play()
        except Exception:
            label.configure(text="")

    def _play(self) -> None:
        if not self.running or not self.frames:
            return
        self.label.configure(image=self.frames[self.index], text="")
        delay = self.delays[self.index]
        self.index = (self.index + 1) % len(self.frames)
        self.label.after(delay, self._play)


class VideoAIStudioApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("green")
        self.title(APP_NAME)
        self.configure(fg_color=WINDOW_BG)
        self.minsize(1050, 720)
        self._set_initial_size()

        self.manager = ConfigManager()
        self.config_data = self.manager.load()
        self.log_queue: queue.Queue[str] = queue.Queue()
        self.worker_thread: threading.Thread | None = None
        self.active_worker = None
        self.loaded_jobs: list[dict] = []

        self._create_vars()
        self._build()
        self._load_config()
        self.after(100, self._drain_logs)

    def _set_initial_size(self) -> None:
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        width = min(max(1100, int(sw * 0.88)), 1450)
        height = min(max(760, int(sh * 0.88)), 940)
        x = max((sw - width) // 2, 0)
        y = max((sh - height) // 2, 0)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _create_vars(self) -> None:
        self.groq_var = ctk.StringVar()
        self.apps_var = ctk.StringVar()
        self.sheet_var = ctk.StringVar()
        self.video_var = ctk.StringVar()
        self.language_var = ctk.StringVar(value="自动识别")
        self.top_var = ctk.BooleanVar(value=False)
        self.current_var = ctk.StringVar(value="未开始")
        self.loaded_var = ctk.StringVar(value="0")
        self.done_var = ctk.StringVar(value="0")
        self.failed_var = ctk.StringVar(value="0")

        # 批量任务统计
        self.total_waiting_var = ctk.StringVar(value="0")
        self.batch_size_var = ctk.StringVar(value="10")
        self.total_batches_var = ctk.StringVar(value="0")
        self.current_batch_var = ctk.StringVar(value="0 / 0")
        self.overall_progress_var = ctk.StringVar(value="0 / 0")

        self.cat_status_var = ctk.StringVar(value="小猫正在等待任务……")

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._build_header()
        self.body = ctk.CTkScrollableFrame(self, fg_color=WINDOW_BG, corner_radius=0)
        self.body.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 18))
        self.body.grid_columnconfigure(0, weight=1)
        self._build_config_card()
        self._build_task_card()
        self._build_result_card()
        self._build_status_card()

    def _build_header(self) -> None:
        frame = ctk.CTkFrame(self, fg_color=HEADER_BG, corner_radius=0)
        frame.grid(row=0, column=0, sticky="ew")
        frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(frame, text=APP_NAME, font=ctk.CTkFont(size=27, weight="bold"), text_color=TEXT).grid(row=0, column=0, sticky="w", padx=28, pady=(13, 0))
        ctk.CTkLabel(frame, text="Google Sheet 视频自动转写客户端", font=ctk.CTkFont(size=13), text_color=MUTED).grid(row=1, column=0, sticky="w", padx=29, pady=(0, 12))
        ctk.CTkSwitch(frame, text="窗口置顶", variable=self.top_var, command=self._toggle_top, progress_color=PRIMARY, text_color=TEXT).grid(row=0, column=1, rowspan=2, padx=28, pady=18)

    def _card(self, row: int) -> ctk.CTkFrame:
        card = ctk.CTkFrame(self.body, fg_color=CARD_BG, border_width=1, border_color=BORDER, corner_radius=16)
        card.grid(row=row, column=0, sticky="ew", pady=(5 if row == 0 else 0, 12))
        return card

    def _title(self, parent, text: str, row: int = 0) -> None:
        ctk.CTkLabel(parent, text=text, font=ctk.CTkFont(size=17, weight="bold"), text_color=TEXT).grid(row=row, column=0, columnspan=5, sticky="w", padx=18, pady=(15, 10))

    def _entry(self, parent, variable, placeholder: str, show: str = "") -> ctk.CTkEntry:
        return ctk.CTkEntry(parent, textvariable=variable, placeholder_text=placeholder, show=show, height=38, fg_color=INPUT_BG, border_color=BORDER, text_color=TEXT)

    def _button(self, parent, text: str, command, primary: bool = False, width: int = 120) -> ctk.CTkButton:
        return ctk.CTkButton(parent, text=text, command=command, width=width, height=38, corner_radius=10,
                             fg_color=PRIMARY if primary else SECONDARY,
                             hover_color=PRIMARY_HOVER if primary else SECONDARY_HOVER,
                             text_color="#FFFFFF" if primary else TEXT,
                             border_width=0 if primary else 1, border_color=BORDER)

    def _build_config_card(self) -> None:
        card = self._card(0)
        card.grid_columnconfigure(1, weight=1)
        self._title(card, "连接配置")
        labels = ["Groq API Key", "Apps Script API", "Google 表格链接"]
        for i, label in enumerate(labels, 1):
            ctk.CTkLabel(card, text=label, text_color=TEXT).grid(row=i, column=0, sticky="w", padx=(18, 10), pady=7)
        self.groq_entry = self._entry(card, self.groq_var, "gsk_...", "●")
        self.groq_entry.grid(row=1, column=1, sticky="ew", pady=7)
        self._button(card, "显示/隐藏", self._toggle_key, width=95).grid(row=1, column=2, padx=7)
        self.apps_entry = self._entry(card, self.apps_var, "https://script.google.com/macros/s/.../exec")
        self.apps_entry.grid(row=2, column=1, sticky="ew", pady=7)
        self._button(card, "测试连接", self._test_connection, width=95).grid(row=2, column=2, padx=7)
        self.sheet_entry = self._entry(card, self.sheet_var, "https://docs.google.com/spreadsheets/...")
        self.sheet_entry.grid(row=3, column=1, sticky="ew", pady=(7, 15))
        self._button(card, "打开表格", self._open_sheet, width=95).grid(row=3, column=2, padx=7, pady=(7, 15))
        self._button(card, "保存配置", self._save_config, primary=True, width=110).grid(row=1, column=3, rowspan=3, padx=(5, 18))

    def _build_task_card(self) -> None:
        card = self._card(1)
        card.grid_columnconfigure(1, weight=1)
        self._title(card, "任务处理")
        ctk.CTkLabel(card, text="Google 表格模式", font=ctk.CTkFont(weight="bold"), text_color=TEXT).grid(row=1, column=0, sticky="w", padx=18, pady=8)
        self._button(card, "读取谷歌表格任务", self._read_jobs, width=180).grid(row=1, column=1, sticky="w", pady=8)
        self._button(card, "开始处理表格链接", self._start_sheet, primary=True, width=180).grid(row=1, column=2, sticky="w", padx=8, pady=8)

        ctk.CTkLabel(card, text="视频链接 / 本地路径", text_color=TEXT).grid(row=2, column=0, sticky="w", padx=(18, 10), pady=(8, 15))
        self.video_textbox = ctk.CTkTextbox(
            card,
            height=88,
            fg_color=INPUT_BG,
            border_width=1,
            border_color=BORDER,
            text_color=TEXT,
            wrap="word"
        )
        self.video_textbox.grid(row=2, column=1, sticky="ew", pady=(8, 15))
        self.video_textbox.insert(
            "1.0",
            "每行粘贴一个视频链接，或点击打开选择一个本地视频"
        )
        self._button(card, "打开", self._choose_file, width=80).grid(row=2, column=2, padx=8, pady=(8, 15))
        self._button(card, "开始逐条处理", self._start_single, primary=True, width=170).grid(row=2, column=3, padx=(0, 18), pady=(8, 15))

        ctk.CTkLabel(card, text="语言", text_color=TEXT).grid(row=3, column=0, sticky="w", padx=18, pady=(0, 15))
        ctk.CTkOptionMenu(card, variable=self.language_var, values=["自动识别", "Tagalog", "English", "Chinese", "German", "Spanish", "French"], fg_color=PRIMARY, button_color=PRIMARY_HOVER).grid(row=3, column=1, sticky="w", pady=(0, 15))

    def _build_result_card(self) -> None:
        card = self._card(2)
        card.grid_columnconfigure(0, weight=1)

        self._title(card, "转写结果")

        ctk.CTkLabel(
            card,
            text="原始文本",
            text_color=TEXT
        ).grid(
            row=1,
            column=0,
            sticky="w",
            padx=18
        )

        self.original = ctk.CTkTextbox(
            card,
            height=190,
            fg_color=INPUT_BG,
            border_width=1,
            border_color=BORDER,
            text_color=TEXT,
            wrap="word"
        )

        self.original.grid(
            row=2,
            column=0,
            sticky="nsew",
            padx=18,
            pady=(6, 10)
        )

        buttons = ctk.CTkFrame(
            card,
            fg_color="transparent"
        )

        buttons.grid(
            row=3,
            column=0,
            sticky="ew",
            padx=18,
            pady=(0, 15)
        )

        self._button(
            buttons,
            "清空",
            self._clear,
            width=90
        ).pack(side="left", padx=(0, 7))

        self._button(
            buttons,
            "复制",
            lambda: self._copy(self.original, "原文"),
            width=90
        ).pack(side="left", padx=7)

        ctk.CTkButton(
            buttons,
            text="停止",
            command=self._stop,
            width=100,
            height=38,
            fg_color=DANGER,
            hover_color="#C55C5C"
        ).pack(side="right")
        
    def _build_status_card(self) -> None:
        card = self._card(3)
        card.grid_columnconfigure(1, weight=1)
        cat_box = ctk.CTkFrame(card, fg_color=HEADER_BG, corner_radius=15, width=175, height=190)
        cat_box.grid(row=0, column=0, rowspan=3, padx=18, pady=18, sticky="ns")
        cat_box.grid_propagate(False)
        cat_label = ctk.CTkLabel(cat_box, text="", width=140, height=130)
        cat_label.pack(pady=(8, 0))
        self.cat_animation = AnimatedGif(cat_label, CAT_GIF)
        ctk.CTkLabel(cat_box, textvariable=self.cat_status_var, wraplength=145, text_color=TEXT).pack(padx=8, pady=(2, 8))

        status = ctk.CTkFrame(card, fg_color="transparent")
        status.grid(row=0, column=1, sticky="ew", padx=(0, 18), pady=(18, 5))
        ctk.CTkLabel(status, text="任务状态", font=ctk.CTkFont(size=17, weight="bold"), text_color=TEXT).pack(anchor="w")
        ctk.CTkLabel(status, textvariable=self.current_var, text_color=PRIMARY_HOVER).pack(anchor="w", pady=(5, 0))
        stats = ctk.CTkLabel(
            status,
            text="",
            text_color=TEXT,
            justify="left",
            anchor="w"
        )
        stats.pack(anchor="w", pady=(5, 0))

        def refresh_stats():
            stats.configure(
                text=(
                    f"待处理：{self.total_waiting_var.get()}    "
                    f"每批：{self.batch_size_var.get()}    "
                    f"预计批次：{self.total_batches_var.get()}\n"
                    f"当前批次：{self.current_batch_var.get()}    "
                    f"总体进度：{self.overall_progress_var.get()}\n"
                    f"读取到任务：{self.loaded_var.get()}    "
                    f"已完成：{self.done_var.get()}    "
                    f"失败：{self.failed_var.get()}"
                )
            )
            self.after(300, refresh_stats)

        refresh_stats()
        ctk.CTkLabel(card, text="运行日志", text_color=TEXT).grid(row=1, column=1, sticky="w", padx=(0, 18))
        self.logbox = ctk.CTkTextbox(card, height=110, fg_color=INPUT_BG, border_width=1, border_color=BORDER, text_color=TEXT)
        self.logbox.grid(row=2, column=1, sticky="nsew", padx=(0, 18), pady=(4, 18))
        self._log("界面启动完成。")

    def _load_config(self) -> None:
        self.groq_var.set(self.config_data.groq_api_key)
        self.apps_var.set(self.config_data.apps_script_url)
        self.sheet_var.set(self.config_data.google_sheet_url)

    def _collect_config(self) -> AppConfig:
        return AppConfig(
            groq_api_key=self.groq_var.get().strip(),
            apps_script_url=self.apps_var.get().strip(),
            google_sheet_url=self.sheet_var.get().strip(),
            temp_dir=self.config_data.temp_dir,
            max_jobs_per_run=self.config_data.max_jobs_per_run,
            batch_interval_seconds=self.config_data.batch_interval_seconds,
            request_timeout=self.config_data.request_timeout,
        )

    def _save_config(self, quiet: bool = False) -> bool:
        config = self._collect_config()
        if config.apps_script_url and ("script.google.com/macros/s/" not in config.apps_script_url or not config.apps_script_url.rstrip().endswith("/exec")):
            messagebox.showwarning("链接错误", "Apps Script API 必须填写部署后的 /exec 链接，不是 Google 表格网址。")
            return False
        self.manager.save(config)
        self.config_data = config
        self._log("配置已保存。")
        if not quiet:
            messagebox.showinfo("保存成功", "配置已保存。")
        return True

    def _toggle_key(self) -> None:
        self.groq_entry.configure(show="" if self.groq_entry.cget("show") else "●")

    def _toggle_top(self) -> None:
        self.attributes("-topmost", bool(self.top_var.get()))
        self._log("已开启窗口置顶。" if self.top_var.get() else "已关闭窗口置顶。")

    def _open_sheet(self) -> None:
        url = self.sheet_var.get().strip()
        if not url:
            messagebox.showwarning("没有链接", "请先填写 Google 表格链接。")
            return
        webbrowser.open(url)

    def _choose_file(self) -> None:
        path = filedialog.askopenfilename(
            title="选择视频",
            filetypes=[
                ("视频文件", "*.mp4 *.mov *.mkv *.avi *.webm *.m4v"),
                ("所有文件", "*.*")
            ]
        )
        if path:
            self.video_textbox.delete("1.0", "end")
            self.video_textbox.insert("1.0", path)

    def _test_connection(self) -> None:
        if not self._save_config(quiet=True):
            return
        def task():
            try:
                from apps_script_api import AppsScriptAPI
                result = AppsScriptAPI(self.config_data.apps_script_url, self.config_data.request_timeout).test_connection()
                self._log(f"Apps Script 连接成功：{result.get('message', 'OK')}")
                self.after(0, lambda: messagebox.showinfo("连接成功", "Apps Script 可以正常访问。"))
            except Exception as error:
                self._error("连接测试失败", error)
        self._run(task)

    def _read_jobs(self) -> None:
        if not self._save_config(quiet=True):
            return

        def task():
            try:
                import math
                from apps_script_api import AppsScriptAPI

                self._status(
                    "正在统计 Waiting 任务……",
                    "小猫正在清点待处理任务……"
                )

                api = AppsScriptAPI(
                    self.config_data.apps_script_url,
                    self.config_data.request_timeout
                )

                total_waiting = api.count_waiting_jobs()
                batch_size = max(
                    1,
                    int(self.config_data.max_jobs_per_run)
                )
                total_batches = (
                    math.ceil(total_waiting / batch_size)
                    if total_waiting > 0
                    else 0
                )

                self.loaded_jobs = api.get_jobs(
                    "Waiting",
                    batch_size
                )

                self.after(
                    0,
                    lambda: self.loaded_var.set(
                        str(len(self.loaded_jobs))
                    )
                )
                self.after(
                    0,
                    lambda: self.total_waiting_var.set(
                        str(total_waiting)
                    )
                )
                self.after(
                    0,
                    lambda: self.batch_size_var.set(
                        str(batch_size)
                    )
                )
                self.after(
                    0,
                    lambda: self.total_batches_var.set(
                        str(total_batches)
                    )
                )
                self.after(
                    0,
                    lambda: self.current_batch_var.set(
                        f"0 / {total_batches}"
                    )
                )
                self.after(
                    0,
                    lambda: self.overall_progress_var.set(
                        f"0 / {total_waiting}"
                    )
                )

                self._log(
                    f"检测到 {total_waiting} 条 Waiting 任务，"
                    f"每批 {batch_size} 条，"
                    f"预计共 {total_batches} 批。"
                )

                if total_waiting > 0:
                    self._status(
                        "任务统计完成",
                        f"小猫找到了 {total_waiting} 个任务。"
                    )
                else:
                    self._status(
                        "没有 Waiting 任务",
                        "小猫暂时没有找到任务。"
                    )

            except Exception as error:
                self._error("读取任务失败", error)

        self._run(task)

    def _start_sheet(self) -> None:
        if not self._save_config(quiet=True):
            return

        errors = self.config_data.validate(
            require_apps_script=True
        )

        if errors:
            messagebox.showwarning(
                "配置不完整",
                "\n".join(errors)
            )
            return

        def task():
            try:
                from task_worker import TaskWorker

                self._status(
                    "正在处理全部表格任务……",
                    "小猫正在批量转写……"
                )

                worker = TaskWorker(
                    self.config_data,
                    log_callback=self._log
                )
                self.active_worker = worker

                summary = worker.run_all_batches()

                self.active_worker = None

                total = int(summary.total)
                completed = int(summary.completed)
                failed = int(summary.failed)
                skipped = int(summary.skipped)
                total_batches = int(summary.total_batches)
                completed_batches = int(summary.completed_batches)
                processed = completed + failed + skipped

                self.after(
                    0,
                    lambda: self.total_waiting_var.set(
                        str(total)
                    )
                )
                self.after(
                    0,
                    lambda: self.total_batches_var.set(
                        str(total_batches)
                    )
                )
                self.after(
                    0,
                    lambda: self.current_batch_var.set(
                        f"{completed_batches} / {total_batches}"
                    )
                )
                self.after(
                    0,
                    lambda: self.overall_progress_var.set(
                        f"{processed} / {total}"
                    )
                )
                self.after(
                    0,
                    lambda: self.loaded_var.set("0")
                )
                self.after(
                    0,
                    lambda: self.done_var.set(
                        str(completed)
                    )
                )
                self.after(
                    0,
                    lambda: self.failed_var.set(
                        str(failed)
                    )
                )

                self._log(
                    "全部批次处理结束："
                    f"总任务 {total} 条，"
                    f"成功 {completed} 条，"
                    f"失败 {failed} 条，"
                    f"完成 {completed_batches}/{total_batches} 批。"
                )

                self._status(
                    "全部表格任务处理完成",
                    "批量任务处理完成，小猫休息一下啦。"
                )

            except Exception as error:
                self.active_worker = None
                self._error(
                    "表格任务处理失败",
                    error
                )

        self._run(task)

    def _find_ffmpeg(self) -> tuple[str | None, str | None, str | None]:
        exe = FFMPEG_DIR / "ffmpeg.exe"
        probe = FFMPEG_DIR / "ffprobe.exe"
        if exe.exists() and probe.exists():
            return str(exe), str(probe), str(FFMPEG_DIR)
        return None, None, None

    def _start_single(self) -> None:
        raw_text = self.video_textbox.get("1.0", "end").strip()

        placeholder = "每行粘贴一个视频链接，或点击打开选择一个本地视频"
        if raw_text == placeholder:
            raw_text = ""

        sources = [
            line.strip()
            for line in raw_text.splitlines()
            if line.strip()
        ]

        if not sources:
            messagebox.showwarning(
                "缺少视频",
                "请每行粘贴一个视频链接，或选择本地视频文件。"
            )
            return

        if not self._save_config(quiet=True):
            return

        if not self.config_data.groq_api_key:
            messagebox.showwarning(
                "配置不完整",
                "请先填写 Groq API Key。"
            )
            return

        def task():
            total = len(sources)
            completed = 0
            failed = 0
            all_texts = []

            for index, source in enumerate(sources, start=1):
                work_dir = (
                    self.config_data.get_temp_path()
                    / f"single_{uuid.uuid4().hex[:10]}"
                )
                work_dir.mkdir(parents=True, exist_ok=True)

                self._status(
                    f"正在处理第 {index}/{total} 条……",
                    f"小猫正在处理第 {index}/{total} 个视频……"
                )
                self._log(f"开始处理第 {index}/{total} 条：{source}")

                try:
                    ffmpeg_path, ffprobe_path, ffmpeg_location = self._find_ffmpeg()
                    path = Path(source).expanduser()

                    if path.exists() and path.is_file():
                        video_path = path.resolve()
                        self._log(f"使用本地视频：{video_path.name}")
                    else:
                        from downloader import VideoDownloader
                        self._status(
                            f"正在下载第 {index}/{total} 条……",
                            "小猫正在下载视频……"
                        )
                        downloader = VideoDownloader(
                            self.config_data.get_temp_path(),
                            self._log,
                            ffmpeg_location
                        )
                        video_path = downloader.download(
                            source,
                            f"single_{index}",
                            work_dir
                        )

                    from audio_extractor import AudioExtractor
                    self._status(
                        f"正在提取第 {index}/{total} 条音频……",
                        "小猫正在提取音频……"
                    )
                    extractor = AudioExtractor(
                        self.config_data.get_temp_path(),
                        self._log,
                        ffmpeg_path,
                        ffprobe_path
                    )
                    audio_path = extractor.extract(
                        video_path,
                        f"single_{index}",
                        work_dir
                    )

                    from groq_transcriber import GroqTranscriber
                    self._status(
                        f"正在转写第 {index}/{total} 条……",
                        "小猫正在认真听视频……"
                    )
                    result = GroqTranscriber(
                        self.config_data.groq_api_key,
                        self.config_data.request_timeout,
                        self._log
                    ).transcribe(audio_path)

                    text = str(result.get("text", "")).strip()
                    language = str(result.get("language", "")).strip()
                    if not text:
                        raise RuntimeError("Groq 返回的转写原文为空。")

                    completed += 1
                    all_texts.append(
                        f"===== 视频 {index}/{total} =====\n"
                        f"来源：{source}\n"
                        f"语言：{language or '未知'}\n\n"
                        f"{text}"
                    )
                    self.after(
                        0,
                        lambda c=completed: self.done_var.set(str(c))
                    )
                    self.after(
                        0,
                        lambda content="\n\n".join(all_texts):
                            self._set_text(self.original, content)
                    )
                    self._log(f"第 {index}/{total} 条处理完成。")

                except Exception as error:
                    failed += 1
                    self.after(
                        0,
                        lambda f=failed: self.failed_var.set(str(f))
                    )
                    self._log(f"第 {index}/{total} 条处理失败：{error}")

                finally:
                    shutil.rmtree(work_dir, ignore_errors=True)

            self._status(
                "多链接处理完成",
                f"处理完成：成功 {completed}，失败 {failed}。"
            )
            self._log(
                f"多链接处理结束：总计 {total}，"
                f"成功 {completed}，失败 {failed}。"
            )

        self._run(task)

    def _stop(self) -> None:
        if self.active_worker is not None:
            self.active_worker.stop()
        self._status("正在请求停止……", "小猫正在停止任务……")
        self._log("已发送停止请求。")

    def _run(self, target) -> None:
        if self.worker_thread and self.worker_thread.is_alive():
            messagebox.showinfo("任务运行中", "当前已有任务正在运行。")
            return
        def wrapped():
            try:
                target()
            finally:
                self.worker_thread = None
        self.worker_thread = threading.Thread(target=wrapped, daemon=True)
        self.worker_thread.start()

    def _status(self, current: str, cat: str) -> None:
        self.after(0, lambda: self.current_var.set(current))
        self.after(0, lambda: self.cat_status_var.set(cat))

    def _log(self, text: str) -> None:
        self.log_queue.put(str(text))

    def _drain_logs(self) -> None:
        try:
            while True:
                text = self.log_queue.get_nowait()
                self.logbox.insert("end", text.rstrip() + "\n")
                self.logbox.see("end")
        except queue.Empty:
            pass
        self.after(100, self._drain_logs)

    def _error(self, title: str, error: Exception) -> None:
        self._log(f"{title}：{error}")
        self._log(traceback.format_exc())
        self._status("处理失败", "任务失败，请查看日志。")
        self.after(0, lambda: messagebox.showerror(title, str(error)))

    def _set_text(self, box: ctk.CTkTextbox, text: str) -> None:
        box.delete("1.0", "end")
        box.insert("1.0", text)

    def _clear(self) -> None:
        self._set_text(self.original, "")
        
    def _copy(self, box: ctk.CTkTextbox, name: str) -> None:
        text = box.get("1.0", "end").strip()
        if not text:
            messagebox.showwarning("没有内容", f"{name}区域没有内容。")
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self._log(f"{name}已复制。")


def launch_app() -> None:
    app = VideoAIStudioApp()
    app.mainloop()
