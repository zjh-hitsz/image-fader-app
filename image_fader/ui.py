"""PyQt6 user interface for Image Fader."""

from __future__ import annotations

from pathlib import Path

from PIL import Image
from PyQt6.QtCore import QEvent, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QDragEnterEvent,
    QDropEvent,
    QImage,
    QPainter,
    QPixmap,
    QShowEvent,
)
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from image_fader.processing import (
    ImageProcessingError,
    create_preview,
    default_output_path,
    fade_image,
    is_supported_image,
    load_image,
    save_image,
)


APP_STYLESHEET = """
QMainWindow, QWidget#centralWidget {
    background-color: #F4F6F8;
}
QWidget {
    color: #172033;
    font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 13px;
}
QGroupBox {
    background: #FFFFFF;
    border: 1px solid #D9E0E7;
    border-radius: 9px;
    margin-top: 13px;
    padding: 14px 10px 10px 10px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 6px;
    color: #334155;
}
QPushButton {
    min-height: 34px;
    border: 1px solid #C7D0DA;
    border-radius: 6px;
    padding: 0 14px;
    background: #FFFFFF;
}
QPushButton:hover { background: #F1F5F9; border-color: #94A3B8; }
QPushButton:pressed { background: #E2E8F0; }
QPushButton:disabled { color: #9AA6B2; background: #E9EDF1; }
QPushButton#primaryButton {
    color: #FFFFFF;
    background: #2463A7;
    border-color: #2463A7;
    font-weight: 600;
}
QPushButton#primaryButton:hover { background: #1E568F; }
QPushButton#saveButton {
    color: #FFFFFF;
    background: #237A5A;
    border-color: #237A5A;
    font-weight: 600;
}
QPushButton#saveButton:hover { background: #1B654A; }
QSlider::groove:horizontal {
    height: 6px;
    border-radius: 3px;
    background: #DCE3EA;
}
QSlider::sub-page:horizontal {
    border-radius: 3px;
    background: #3B82C4;
}
QSlider::handle:horizontal {
    width: 18px;
    height: 18px;
    margin: -6px 0;
    border-radius: 9px;
    background: #FFFFFF;
    border: 2px solid #2B6FAF;
}
QCheckBox { spacing: 8px; font-weight: 600; }
QCheckBox::indicator { width: 17px; height: 17px; }
QSpinBox {
    min-height: 28px;
    border: 1px solid #CBD5E1;
    border-radius: 5px;
    background: #FFFFFF;
    padding: 0 5px;
}
QStatusBar { background: #E9EEF3; color: #526174; }
"""


class ImagePreview(QFrame):
    """A responsive image preview that also accepts local file drops."""

    image_dropped = pyqtSignal(str)

    def __init__(self, empty_text: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._empty_text = empty_text
        self._pixmap: QPixmap | None = None
        self._has_transparency = False

        self.setAcceptDrops(True)
        self.setMinimumSize(300, 320)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setToolTip("可将 PNG、JPG、JPEG 或 WEBP 图片拖到这里")
        self.setStyleSheet(
            "ImagePreview { background: #FAFBFC; border: 1px dashed #B9C4CF; "
            "border-radius: 6px; }"
        )

    def clear_image(self) -> None:
        self._pixmap = None
        self._has_transparency = False
        self.update()

    def set_pil_image(self, image: Image.Image) -> None:
        rgba = image.convert("RGBA")
        raw = rgba.tobytes("raw", "RGBA")
        qimage = QImage(
            raw,
            rgba.width,
            rgba.height,
            rgba.width * 4,
            QImage.Format.Format_RGBA8888,
        ).copy()
        self._pixmap = QPixmap.fromImage(qimage)
        alpha_extrema = rgba.getchannel("A").getextrema()
        self._has_transparency = alpha_extrema[0] < 255
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt API naming
        return QSize(430, 430)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802
        urls = event.mimeData().urls()
        if any(url.isLocalFile() and is_supported_image(url.toLocalFile()) for url in urls):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802
        for url in event.mimeData().urls():
            if url.isLocalFile() and is_supported_image(url.toLocalFile()):
                self.image_dropped.emit(url.toLocalFile())
                event.acceptProposedAction()
                return
        event.ignore()

    def paintEvent(self, event: QEvent) -> None:  # noqa: N802
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        content = self.rect().adjusted(18, 18, -18, -18)
        if self._pixmap is None:
            painter.setPen(QColor("#718096"))
            painter.drawText(
                content,
                Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                self._empty_text,
            )
            return

        if self._has_transparency:
            painter.fillRect(content, QColor("#EEF1F4"))

        scaled = self._pixmap.scaled(
            content.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        x = content.left() + (content.width() - scaled.width()) // 2
        y = content.top() + (content.height() - scaled.height()) // 2
        painter.drawPixmap(x, y, scaled)


class MainWindow(QMainWindow):
    """Single-window image fading application."""

    def __init__(self) -> None:
        super().__init__()
        self.source_path: Path | None = None
        self.source_image: Image.Image | None = None
        self.preview_image: Image.Image | None = None

        self.setWindowTitle("图片淡化工具 · Image Fader")
        self.setMinimumSize(1060, 680)
        self.resize(1280, 760)
        self.setStyleSheet(APP_STYLESHEET)
        self._startup_position_checked = False

        self.preview_timer = QTimer(self)
        self.preview_timer.setSingleShot(True)
        self.preview_timer.setInterval(45)
        self.preview_timer.timeout.connect(self.refresh_processed_preview)

        self._build_ui()
        self._connect_signals()
        self.center_on_primary_screen()
        self.statusBar().showMessage("就绪 · 图片仅在本机处理，不会上传")

    def center_on_primary_screen(self) -> None:
        """Move the window to the center of the current primary screen."""

        application = QApplication.instance()
        primary_screen = application.primaryScreen() if application else None
        if primary_screen is None:
            return

        screen_geometry = primary_screen.availableGeometry()
        screen_center = screen_geometry.center()
        window_center = self.frameGeometry().center()
        self.move(self.pos() + (screen_center - window_center))

    def is_on_visible_screen(self) -> bool:
        """Return whether a useful part of the window is visible on any screen."""

        application = QApplication.instance()
        if application is None:
            return True

        window_geometry = self.frameGeometry()
        for screen in application.screens():
            intersection = screen.availableGeometry().intersected(window_geometry)
            minimum_width = min(80, window_geometry.width())
            minimum_height = min(60, window_geometry.height())
            if intersection.width() >= minimum_width and intersection.height() >= minimum_height:
                return True
        return False

    def ensure_window_visible(self) -> bool:
        """Recover an off-screen window by centering it on the primary screen.

        Returns ``True`` when the window had to be moved.
        """

        if self.is_on_visible_screen():
            return False
        self.center_on_primary_screen()
        return True

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 - Qt API naming
        super().showEvent(event)
        if not self._startup_position_checked:
            self._startup_position_checked = True
            # Re-check after native window decorations and monitor geometry are
            # available. This recovers positions saved by Windows or Qt that
            # belong to a disconnected monitor.
            QTimer.singleShot(0, self.ensure_window_visible)

    def _build_ui(self) -> None:
        central = QWidget(self)
        central.setObjectName("centralWidget")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(22, 18, 22, 16)
        root.setSpacing(12)

        title = QLabel("图片淡化工具")
        title.setStyleSheet("font-size: 23px; font-weight: 700; color: #172033;")
        subtitle = QLabel("用于论文配图、示意图和 PPT 背景的本地轻量处理工具")
        subtitle.setStyleSheet("color: #66768A; font-size: 12px;")
        root.addWidget(title)
        root.addWidget(subtitle)

        workspace = QHBoxLayout()
        workspace.setSpacing(14)
        root.addLayout(workspace, 1)

        source_group = QGroupBox("原图")
        source_layout = QVBoxLayout(source_group)
        self.source_preview = ImagePreview("拖拽图片到这里\n或点击下方“导入图片”")
        source_layout.addWidget(self.source_preview, 1)
        self.source_info = QLabel("尚未导入图片")
        self.source_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.source_info.setStyleSheet("color: #718096; font-size: 12px;")
        source_layout.addWidget(self.source_info)
        workspace.addWidget(source_group, 1)

        controls_group = QGroupBox("淡化设置")
        controls_group.setFixedWidth(274)
        controls_layout = QVBoxLayout(controls_group)
        controls_layout.setContentsMargins(16, 20, 16, 16)
        controls_layout.setSpacing(12)

        amount_row = QHBoxLayout()
        amount_caption = QLabel("淡化程度")
        amount_caption.setStyleSheet("font-weight: 600;")
        self.amount_value = QLabel("30%")
        self.amount_value.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.amount_value.setStyleSheet(
            "font-size: 25px; font-weight: 700; color: #2463A7;"
        )
        amount_row.addWidget(amount_caption)
        amount_row.addStretch()
        amount_row.addWidget(self.amount_value)
        controls_layout.addLayout(amount_row)

        self.amount_slider = QSlider(Qt.Orientation.Horizontal)
        self.amount_slider.setRange(0, 100)
        self.amount_slider.setValue(30)
        self.amount_slider.setTickInterval(10)
        self.amount_slider.setToolTip("0% 为原图，100% 为完全白化或透明")
        controls_layout.addWidget(self.amount_slider)

        scale_row = QHBoxLayout()
        zero_label = QLabel("0% 原图")
        full_label = QLabel("100% 极淡")
        for label in (zero_label, full_label):
            label.setStyleSheet("color: #7B8796; font-size: 11px;")
        scale_row.addWidget(zero_label)
        scale_row.addStretch()
        scale_row.addWidget(full_label)
        controls_layout.addLayout(scale_row)

        preset_caption = QLabel("快速预设")
        preset_caption.setStyleSheet("font-weight: 600; margin-top: 5px;")
        controls_layout.addWidget(preset_caption)

        self.paper_button = QPushButton("科研论文淡化  30%")
        self.ppt_button = QPushButton("PPT 背景  50%")
        self.watermark_button = QPushButton("极淡水印  70%")
        controls_layout.addWidget(self.paper_button)
        controls_layout.addWidget(self.ppt_button)
        controls_layout.addWidget(self.watermark_button)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet("color: #DDE3EA;")
        controls_layout.addWidget(separator)

        self.transparent_checkbox = QCheckBox("输出透明背景 PNG")
        self.transparent_checkbox.setToolTip(
            "删除白色/近白色背景，保存为带真实 alpha 通道的 PNG"
        )
        controls_layout.addWidget(self.transparent_checkbox)

        tolerance_row = QHBoxLayout()
        self.tolerance_label = QLabel("白色容差")
        self.tolerance_label.setStyleSheet("color: #5E6C7D;")
        self.tolerance_spin = QSpinBox()
        self.tolerance_spin.setRange(0, 50)
        self.tolerance_spin.setValue(12)
        self.tolerance_spin.setSuffix(" 级")
        self.tolerance_spin.setEnabled(False)
        self.tolerance_spin.setToolTip("0 只移除纯白；数值越大，越多近白色边缘会透明")
        tolerance_row.addWidget(self.tolerance_label)
        tolerance_row.addStretch()
        tolerance_row.addWidget(self.tolerance_spin)
        controls_layout.addLayout(tolerance_row)

        self.mode_hint = QLabel("普通模式：向白色混合，PNG/JPG 均可保存")
        self.mode_hint.setWordWrap(True)
        self.mode_hint.setStyleSheet(
            "background: #EEF4FA; border-radius: 5px; padding: 8px; "
            "color: #4C6075; font-size: 11px;"
        )
        controls_layout.addWidget(self.mode_hint)
        controls_layout.addStretch()
        workspace.addWidget(controls_group)

        output_group = QGroupBox("处理后")
        output_layout = QVBoxLayout(output_group)
        self.output_preview = ImagePreview("处理结果将在这里实时预览")
        output_layout.addWidget(self.output_preview, 1)
        self.output_info = QLabel("等待图片")
        self.output_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.output_info.setStyleSheet("color: #718096; font-size: 12px;")
        output_layout.addWidget(self.output_info)
        workspace.addWidget(output_group, 1)

        action_row = QHBoxLayout()
        action_row.addStretch()
        self.open_button = QPushButton("导入图片")
        self.open_button.setObjectName("primaryButton")
        self.open_button.setMinimumWidth(150)
        self.save_button = QPushButton("保存图片")
        self.save_button.setObjectName("saveButton")
        self.save_button.setMinimumWidth(150)
        self.save_button.setEnabled(False)
        action_row.addWidget(self.open_button)
        action_row.addWidget(self.save_button)
        action_row.addStretch()
        root.addLayout(action_row)

        status = QStatusBar(self)
        status.setSizeGripEnabled(True)
        self.setStatusBar(status)

    def _connect_signals(self) -> None:
        self.open_button.clicked.connect(self.choose_image)
        self.save_button.clicked.connect(self.choose_save_path)
        self.source_preview.image_dropped.connect(self.open_image)
        self.output_preview.image_dropped.connect(self.open_image)

        self.amount_slider.valueChanged.connect(self._settings_changed)
        self.transparent_checkbox.toggled.connect(self._transparency_changed)
        self.tolerance_spin.valueChanged.connect(self._settings_changed)
        self.paper_button.clicked.connect(lambda: self.amount_slider.setValue(30))
        self.ppt_button.clicked.connect(lambda: self.amount_slider.setValue(50))
        self.watermark_button.clicked.connect(lambda: self.amount_slider.setValue(70))

    def choose_image(self) -> None:
        start_directory = str(self.source_path.parent) if self.source_path else str(Path.home())
        path, _ = QFileDialog.getOpenFileName(
            self,
            "选择图片",
            start_directory,
            "支持的图片 (*.png *.jpg *.jpeg *.webp);;PNG (*.png);;JPEG (*.jpg *.jpeg);;WEBP (*.webp)",
        )
        if path:
            self.open_image(path)

    def open_image(self, path: str) -> None:
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            image = load_image(path)
            preview = create_preview(image)
        except (ImageProcessingError, Image.DecompressionBombError) as exc:
            QMessageBox.critical(self, "无法导入图片", str(exc))
            self.statusBar().showMessage("导入失败")
            return
        finally:
            QApplication.restoreOverrideCursor()

        self.source_path = Path(path)
        self.source_image = image
        self.preview_image = preview
        self.source_preview.set_pil_image(preview)
        self.source_info.setText(
            f"{self.source_path.name}  ·  {image.width} × {image.height} px"
        )
        self.save_button.setEnabled(True)
        self.refresh_processed_preview()
        self.statusBar().showMessage(f"已导入：{self.source_path.name}", 4000)

    def _settings_changed(self) -> None:
        self.amount_value.setText(f"{self.amount_slider.value()}%")
        if self.preview_image is not None:
            self.preview_timer.start()

    def _transparency_changed(self, checked: bool) -> None:
        self.tolerance_spin.setEnabled(checked)
        self.mode_hint.setText(
            "透明模式：白色背景会转为真实 alpha；输出固定为 PNG。浅灰仅是透明预览底色。"
            if checked
            else "普通模式：向白色混合，PNG/JPG 均可保存"
        )
        self._settings_changed()

    def refresh_processed_preview(self) -> None:
        if self.preview_image is None:
            return

        result = fade_image(
            self.preview_image,
            self.amount_slider.value(),
            transparent_background=self.transparent_checkbox.isChecked(),
            white_tolerance=self.tolerance_spin.value(),
        )
        self.output_preview.set_pil_image(result)
        mode = "透明 PNG" if self.transparent_checkbox.isChecked() else "普通淡化"
        self.output_info.setText(
            f"{mode}  ·  淡化 {self.amount_slider.value()}%  ·  保持原始尺寸"
        )

    def choose_save_path(self) -> None:
        if self.source_image is None or self.source_path is None:
            return

        transparent = self.transparent_checkbox.isChecked()
        suggested = default_output_path(self.source_path, png_only=True)
        file_filter = "PNG 图片 (*.png)" if transparent else "PNG 图片 (*.png);;JPEG 图片 (*.jpg *.jpeg)"
        path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "保存淡化后的图片",
            str(suggested),
            file_filter,
        )
        if not path:
            return

        destination = Path(path)
        if transparent:
            if destination.suffix.lower() != ".png":
                destination = destination.with_suffix(".png")
        elif destination.suffix.lower() not in {".png", ".jpg", ".jpeg"}:
            extension = ".jpg" if "JPEG" in selected_filter else ".png"
            destination = destination.with_suffix(extension)

        self._save_to(destination)

    def _save_to(self, destination: Path) -> None:
        if self.source_image is None:
            return

        self.statusBar().showMessage("正在处理原始分辨率图片…")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        QApplication.processEvents()
        try:
            result = fade_image(
                self.source_image,
                self.amount_slider.value(),
                transparent_background=self.transparent_checkbox.isChecked(),
                white_tolerance=self.tolerance_spin.value(),
            )
            saved = save_image(result, destination)
        except (ImageProcessingError, OSError, ValueError) as exc:
            QMessageBox.critical(self, "保存失败", str(exc))
            self.statusBar().showMessage("保存失败")
            return
        finally:
            QApplication.restoreOverrideCursor()

        kind = "透明 PNG（真实 alpha）" if self.transparent_checkbox.isChecked() else saved.suffix.upper().lstrip(".")
        self.statusBar().showMessage(f"保存完成：{saved}", 8000)
        QMessageBox.information(
            self,
            "保存完成",
            f"图片已保存。\n\n格式：{kind}\n尺寸：{result.width} × {result.height} px\n位置：{saved}",
        )
