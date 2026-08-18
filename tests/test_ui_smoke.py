from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from image_fader.ui import MainWindow  # noqa: E402


class UiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.application = QApplication.instance() or QApplication([])

    def test_window_loads_image_and_refreshes_both_modes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "ui_sample.png"
            Image.new("RGB", (120, 80), "white").save(path)

            window = MainWindow()
            window.open_image(str(path))
            self.application.processEvents()

            self.assertIsNotNone(window.source_image)
            self.assertEqual(window.source_image.size, (120, 80))
            self.assertTrue(window.save_button.isEnabled())

            window.amount_slider.setValue(50)
            window.transparent_checkbox.setChecked(True)
            window.refresh_processed_preview()
            self.application.processEvents()

            self.assertIn("透明 PNG", window.output_info.text())
            self.assertTrue(window.tolerance_spin.isEnabled())
            window.close()

    def test_off_screen_window_is_recentered_on_primary_screen(self) -> None:
        window = MainWindow()
        window.show()
        self.application.processEvents()

        primary = self.application.primaryScreen().availableGeometry()
        window.center_on_primary_screen()
        self.application.processEvents()
        centered = window.frameGeometry().center()
        # Native window frames can add a 1-2 px platform-specific offset.
        self.assertLessEqual(abs(centered.x() - primary.center().x()), 4)
        self.assertLessEqual(abs(centered.y() - primary.center().y()), 4)

        window.move(100_000, 100_000)
        self.application.processEvents()
        self.assertFalse(window.is_on_visible_screen())
        self.assertTrue(window.ensure_window_visible())
        self.application.processEvents()
        self.assertTrue(window.is_on_visible_screen())
        window.close()


if __name__ == "__main__":
    unittest.main()
