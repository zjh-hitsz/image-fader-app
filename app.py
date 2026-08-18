"""Application entry point for Image Fader."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication

from image_fader.ui import MainWindow


def configure_chinese_font(application: QApplication) -> None:
    """Select a CJK-capable UI font, including on minimal Qt platforms."""

    preferred_families = (
        "Microsoft YaHei UI",
        "Microsoft YaHei",
        "Noto Sans CJK SC",
        "Noto Sans SC",
        "SimHei",
    )
    available = set(QFontDatabase.families())

    if sys.platform == "win32" and not any(name in available for name in preferred_families):
        fonts_folder = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        for filename in ("msyh.ttc", "NotoSansSC-VF.ttf", "simhei.ttf"):
            font_path = fonts_folder / filename
            if font_path.is_file():
                font_id = QFontDatabase.addApplicationFont(str(font_path))
                if font_id >= 0:
                    available.update(QFontDatabase.applicationFontFamilies(font_id))
                    break

    for family in preferred_families:
        if family in available:
            application.setFont(QFont(family, 9))
            return


def main() -> int:
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "LocalTools.ImageFader.1"
            )
        except (AttributeError, OSError):
            pass

    application = QApplication(sys.argv)
    application.setApplicationName("Image Fader")
    application.setApplicationDisplayName("图片淡化工具")
    application.setOrganizationName("Local Research Tools")
    application.setStyle("Fusion")
    configure_chinese_font(application)

    window = MainWindow()
    window.show()
    window.ensure_window_visible()
    return application.exec()


if __name__ == "__main__":
    raise SystemExit(main())
