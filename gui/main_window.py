import os
import sys
import threading
from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QTextEdit, QProgressBar, QFileDialog,
    QGroupBox, QCheckBox, QSpinBox, QComboBox, QMessageBox,
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import load_config, save_config
from utils.file_utils import find_files, find_txt, VIDEO_EXTS, IMAGE_EXTS
from core.text_processor import generate_summary_and_name, save_results
from core.video_processor import process_videos
from core.image_processor import process_images
from core.template_generator import generate_template_image


class Signals(QObject):
    log = pyqtSignal(str)
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(str)
    error = pyqtSignal(str)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.running = False
        self.signals = Signals()
        self.signals.log.connect(self._append_log)
        self.signals.progress.connect(self._update_progress)
        self.signals.finished.connect(self._on_finished)
        self.signals.error.connect(self._on_error)
        self._init_ui()

    def _init_ui(self):
        self.setWindowTitle("微短剧批量处理工具 v1.0")
        self.setMinimumSize(700, 750)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(8)

        # ── 文件选择 ──
        grp_file = QGroupBox("文件选择")
        fl = QVBoxLayout(grp_file)

        h1 = QHBoxLayout()
        h1.addWidget(QLabel("源文件夹A:"))
        self.le_source = QLineEdit()
        self.le_source.setPlaceholderText("包含视频、图片、TXT的文件夹")
        h1.addWidget(self.le_source)
        btn_src = QPushButton("浏览")
        btn_src.clicked.connect(lambda: self._browse_folder(self.le_source))
        h1.addWidget(btn_src)
        fl.addLayout(h1)

        h2 = QHBoxLayout()
        h2.addWidget(QLabel("输出目录:"))
        self.le_output = QLineEdit()
        self.le_output.setPlaceholderText("处理后的文件夹存放位置")
        h2.addWidget(self.le_output)
        btn_out = QPushButton("浏览")
        btn_out.clicked.connect(lambda: self._browse_folder(self.le_output))
        h2.addWidget(btn_out)
        fl.addLayout(h2)
        layout.addWidget(grp_file)

        # ── AI 配置 ──
        grp_ai = QGroupBox("AI 配置")
        al = QVBoxLayout(grp_ai)

        h3 = QHBoxLayout()
        h3.addWidget(QLabel("API地址:"))
        self.le_api_url = QLineEdit()
        self.le_api_url.setPlaceholderText("https://www.fhl.mom/v1")
        h3.addWidget(self.le_api_url)
        al.addLayout(h3)

        h3b = QHBoxLayout()
        h3b.addWidget(QLabel("API Key:"))
        self.le_apikey = QLineEdit()
        self.le_apikey.setEchoMode(QLineEdit.Password)
        h3b.addWidget(self.le_apikey)
        al.addLayout(h3b)

        h4 = QHBoxLayout()
        h4.addWidget(QLabel("文本模型:"))
        self.cb_text_model = QComboBox()
        self.cb_text_model.addItems([
            "doubao-seed-2-0-lite-260428",
            "doubao-seed-2-0-mini-260428",
            "doubao-seed-1-6-flash-250615",
            "doubao-1-5-pro-32k-250115",
            "deepseek-v4-flash-260425",
            "gpt-5.2",
        ])
        h4.addWidget(self.cb_text_model)
        al.addLayout(h4)

        h5 = QHBoxLayout()
        h5.addWidget(QLabel("生图模型:"))
        self.cb_img_model = QComboBox()
        self.cb_img_model.addItems([
            "gpt-image-2",
            "doubao-seedream-5-0-260128",
            "doubao-seedream-4-5-251128",
            "doubao-seedream-4-0-250828",
        ])
        h5.addWidget(self.cb_img_model)
        al.addLayout(h5)
        layout.addWidget(grp_ai)

        # ── 公司资料图 ──
        grp_tpl = QGroupBox("公司资料图")
        tl = QVBoxLayout(grp_tpl)

        h6 = QHBoxLayout()
        h6.addWidget(QLabel("模板图片:"))
        self.le_template = QLineEdit()
        self.le_template.setPlaceholderText("成本配置比例情况报告模板")
        h6.addWidget(self.le_template)
        btn_tpl = QPushButton("浏览")
        btn_tpl.clicked.connect(lambda: self._browse_file(self.le_template))
        h6.addWidget(btn_tpl)
        tl.addLayout(h6)
        layout.addWidget(grp_tpl)

        # ── 操作按钮 ──
        hl_btn = QHBoxLayout()
        self.btn_start = QPushButton("开始处理")
        self.btn_start.setMinimumHeight(36)
        self.btn_start.clicked.connect(self._start)
        hl_btn.addWidget(self.btn_start)

        self.btn_stop = QPushButton("停止")
        self.btn_stop.setMinimumHeight(36)
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._stop)
        hl_btn.addWidget(self.btn_stop)
        layout.addLayout(hl_btn)

        # ── 进度条 ──
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        self.lbl_status = QLabel("就绪")
        layout.addWidget(self.lbl_status)

        # ── 日志 ──
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(250)
        layout.addWidget(self.log_text)

        self._load_values()

    def _load_values(self):
        c = self.cfg
        if c.get("volc_api_key"):
            self.le_apikey.setText(c["volc_api_key"])
        if c.get("api_base_url"):
            self.le_api_url.setText(c["api_base_url"])
        if c.get("output_dir"):
            self.le_output.setText(c["output_dir"])
        if c.get("template_image"):
            self.le_template.setText(c["template_image"])
        idx = self.cb_text_model.findText(c.get("text_model", ""))
        if idx >= 0:
            self.cb_text_model.setCurrentIndex(idx)
        idx2 = self.cb_img_model.findText(c.get("image_model", ""))
        if idx2 >= 0:
            self.cb_img_model.setCurrentIndex(idx2)

    def _save_values(self):
        self.cfg["volc_api_key"] = self.le_apikey.text().strip()
        self.cfg["api_base_url"] = self.le_api_url.text().strip()
        self.cfg["output_dir"] = self.le_output.text().strip()
        self.cfg["template_image"] = self.le_template.text().strip()
        self.cfg["text_model"] = self.cb_text_model.currentText()
        self.cfg["image_model"] = self.cb_img_model.currentText()
        save_config(self.cfg)

    def _browse_folder(self, le):
        path = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if path:
            le.setText(path)

    def _browse_file(self, le):
        path, _ = QFileDialog.getOpenFileName(self, "选择文件", filter="图片 (*.png *.jpg *.jpeg *.bmp)")
        if path:
            le.setText(path)

    def _append_log(self, msg):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_text.append(f"[{ts}] {msg}")

    def _update_progress(self, pct, text):
        self.progress_bar.setValue(pct)
        self.lbl_status.setText(text)

    def _on_finished(self, msg):
        self.running = False
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.progress_bar.setValue(100)
        self.lbl_status.setText("完成")
        self._append_log(msg)
        self._save_values()

    def _on_error(self, msg):
        self.running = False
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self._append_log(f"错误: {msg}")

    def _stop(self):
        self.running = False
        self._append_log("用户停止了处理")

    def _start(self):
        source = self.le_source.text().strip()
        if not source or not os.path.isdir(source):
            QMessageBox.warning(self, "提示", "请选择有效的源文件夹A")
            return

        api_key = self.le_apikey.text().strip()
        if not api_key:
            QMessageBox.warning(self, "提示", "请填写火山引擎 API Key")
            return

        output_base = self.le_output.text().strip()
        if not output_base:
            output_base = os.path.join(os.path.dirname(source), "output")

        self.running = True
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.progress_bar.setValue(0)
        self.log_text.clear()
        self._save_values()

        text_model = self.cb_text_model.currentText()
        image_model = self.cb_img_model.currentText()
        template_path = self.le_template.text().strip()
        api_base_url = self.le_api_url.text().strip()

        thread = threading.Thread(
            target=self._run_pipeline,
            args=(source, output_base, api_key, api_base_url, text_model, image_model, template_path),
            daemon=True,
        )
        thread.start()

    def _run_pipeline(self, source, output_base, api_key, api_base_url, text_model, image_model, template_path):
        sig = self.signals
        log = sig.log.emit
        prog = sig.progress.emit

        try:
            # 1. 扫描源文件夹
            log(f"扫描源文件夹: {source}")
            video_files = find_files(source, VIDEO_EXTS)
            image_files = find_files(source, IMAGE_EXTS)
            txt_file = find_txt(source)

            if not txt_file:
                sig.error.emit("源文件夹中未找到 TXT 文件")
                return
            if not video_files:
                sig.error.emit("源文件夹中未找到视频文件")
                return

            log(f"发现: {len(video_files)}个视频, {len(image_files)}张图片, 1个TXT")
            prog(5, "开始处理...")

            # 2. 文本处理：生成简介和副名
            log("── 步骤1: 文本处理 ──")
            summary, sub_name = generate_summary_and_name(
                txt_file, api_key, text_model, log_cb=log
            )
            prog(25, f"副名: {sub_name}")

            # 3. 创建输出文件夹并保存文本
            temp_dir = os.path.join(output_base, "temp_processing")
            output_dir, _, _ = save_results(temp_dir, summary, sub_name)
            log(f"输出文件夹: {output_dir}")
            prog(30, "文本处理完成")

            # 4. 视频处理
            log("── 步骤2: 视频处理 ──")
            video_results, total_duration = process_videos(
                video_files, output_dir, sub_name, log_cb=log
            )
            episode_count = len(video_results)
            prog(55, f"视频处理完成: {episode_count}集")

            # 5. 图像处理
            if image_files:
                log("── 步骤3: 海报图处理 ──")
                img_results = process_images(
                    image_files, output_dir, sub_name, api_key,
                    image_model=image_model, log_cb=log
                )
                prog(75, "海报图处理完成")
            else:
                log("未发现图片文件，跳过图像处理")
                prog(75, "跳过图像处理")

            # 6. 公司资料图
            if template_path and os.path.isfile(template_path):
                log("── 步骤4: 公司资料图 ──")
                generate_template_image(
                    template_path, output_dir, sub_name,
                    episode_count, total_duration,
                    api_key=api_key, api_base_url=api_base_url,
                    image_model=image_model, log_cb=log
                )
                prog(90, "公司资料图完成")
            else:
                log("未设置模板图片，跳过公司资料图生成")
                prog(90, "跳过公司资料图")

            total_min = int(total_duration) // 60
            sig.finished.emit(
                f"全部完成! 副名={sub_name}, {episode_count}集, 总时长{total_min}分钟\n"
                f"输出目录: {output_dir}"
            )

        except Exception as e:
            sig.error.emit(str(e))
