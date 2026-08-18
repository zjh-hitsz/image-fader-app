from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PIL import Image, features

from image_fader.processing import (
    create_preview,
    default_output_path,
    fade_image,
    load_image,
    save_image,
)


class ImageProcessingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_directory = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp_directory.name)

    def tearDown(self) -> None:
        self.temp_directory.cleanup()

    def test_normal_fade_formula_and_dimensions(self) -> None:
        source = Image.new("RGBA", (7, 5), (20, 100, 200, 255))

        unchanged = fade_image(source, 0)
        half = fade_image(source, 50)
        white = fade_image(source, 100)

        self.assertEqual(unchanged.size, source.size)
        self.assertEqual(half.size, source.size)
        self.assertEqual(white.size, source.size)
        self.assertEqual(unchanged.getpixel((0, 0)), (20, 100, 200, 255))
        # Pillow's blend uses deterministic integer truncation for half values.
        self.assertEqual(half.getpixel((0, 0)), (137, 177, 227, 255))
        self.assertEqual(white.getpixel((0, 0)), (255, 255, 255, 255))

    def test_transparent_mode_removes_white_and_fades_foreground_alpha(self) -> None:
        source = Image.new("RGBA", (4, 1), (255, 255, 255, 255))
        source.putpixel((1, 0), (0, 0, 0, 255))
        source.putpixel((2, 0), (220, 10, 10, 255))
        source.putpixel((3, 0), (0, 0, 0, 100))

        result = fade_image(
            source,
            50,
            transparent_background=True,
            white_tolerance=0,
        )

        self.assertEqual(result.size, source.size)
        self.assertEqual(result.mode, "RGBA")
        self.assertEqual(result.getpixel((0, 0))[3], 0)
        self.assertIn(result.getpixel((1, 0))[3], (127, 128))
        self.assertIn(result.getpixel((2, 0))[3], (127, 128))
        self.assertEqual(result.getpixel((3, 0))[3], 50)

    def test_near_white_tolerance_is_feathered(self) -> None:
        source = Image.new("RGBA", (3, 1), (255, 255, 255, 255))
        source.putpixel((1, 0), (250, 250, 250, 255))
        source.putpixel((2, 0), (240, 240, 240, 255))

        result = fade_image(
            source,
            0,
            transparent_background=True,
            white_tolerance=12,
        )
        alpha = result.getchannel("A")

        self.assertEqual(alpha.getpixel((0, 0)), 0)
        self.assertGreater(alpha.getpixel((1, 0)), 0)
        self.assertLess(alpha.getpixel((1, 0)), 255)
        self.assertEqual(alpha.getpixel((2, 0)), 255)

    def test_png_and_jpeg_input_and_output(self) -> None:
        source = Image.new("RGB", (17, 11), (45, 120, 210))
        png_input = self.folder / "sample.png"
        jpg_input = self.folder / "sample.jpg"
        source.save(png_input)
        source.save(jpg_input, quality=95)

        for input_path in (png_input, jpg_input):
            with self.subTest(input=input_path.suffix):
                loaded = load_image(input_path)
                self.assertEqual(loaded.mode, "RGBA")
                self.assertEqual(loaded.size, (17, 11))

        processed = fade_image(load_image(png_input), 30)
        png_output = save_image(processed, self.folder / "output.png")
        jpg_output = save_image(processed, self.folder / "output.jpg")

        with Image.open(png_output) as png:
            self.assertEqual(png.mode, "RGBA")
            self.assertEqual(png.size, (17, 11))
        with Image.open(jpg_output) as jpg:
            self.assertEqual(jpg.mode, "RGB")
            self.assertEqual(jpg.size, (17, 11))

    @unittest.skipUnless(features.check("webp"), "Pillow build has no WEBP codec")
    def test_webp_input(self) -> None:
        path = self.folder / "sample.webp"
        Image.new("RGB", (9, 6), (1, 2, 3)).save(path, format="WEBP", lossless=True)
        loaded = load_image(path)
        self.assertEqual(loaded.size, (9, 6))
        self.assertEqual(loaded.mode, "RGBA")

    def test_saved_transparent_png_has_real_alpha_channel(self) -> None:
        source = Image.new("RGBA", (8, 4), "white")
        for x in range(2, 6):
            for y in range(1, 3):
                source.putpixel((x, y), (15, 60, 100, 255))

        processed = fade_image(
            source,
            30,
            transparent_background=True,
            white_tolerance=0,
        )
        output = save_image(processed, self.folder / "transparent.png")

        with Image.open(output) as reopened:
            self.assertEqual(reopened.mode, "RGBA")
            minimum, maximum = reopened.getchannel("A").getextrema()
            self.assertEqual(minimum, 0)
            self.assertEqual(maximum, 178)
            self.assertEqual(reopened.getpixel((0, 0))[3], 0)

        # PNG IHDR color type 6 means true RGBA, rather than an RGB image that
        # merely looks transparent because a checkerboard was baked into it.
        self.assertEqual(output.read_bytes()[25], 6)

    def test_preview_and_default_filename(self) -> None:
        preview = create_preview(Image.new("RGBA", (3000, 1500)), (600, 600))
        self.assertEqual(preview.size, (600, 300))
        self.assertEqual(
            default_output_path(self.folder / "figure.v2.jpeg"),
            self.folder / "figure.v2_faded.png",
        )


if __name__ == "__main__":
    unittest.main()
