"""Pure Pillow image-processing functions used by the GUI and tests."""

from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageChops, ImageOps, UnidentifiedImageError


SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


class ImageProcessingError(RuntimeError):
    """Raised when an input image cannot be decoded or processed."""


def is_supported_image(path: str | Path) -> bool:
    """Return whether *path* has one of the file extensions accepted by the app."""

    return Path(path).suffix.lower() in SUPPORTED_EXTENSIONS


def load_image(path: str | Path) -> Image.Image:
    """Load one image, apply its EXIF orientation, and detach it from the file.

    The returned image is always RGBA so the rest of the application has a
    predictable representation, including for JPEG inputs without an alpha
    channel.
    """

    source = Path(path)
    if not is_supported_image(source):
        formats = ", ".join(sorted(ext.upper().lstrip(".") for ext in SUPPORTED_EXTENSIONS))
        raise ImageProcessingError(f"不支持的图片格式。请选择：{formats}")

    try:
        with Image.open(source) as opened:
            opened.load()
            oriented = ImageOps.exif_transpose(opened)
            return oriented.convert("RGBA").copy()
    except (FileNotFoundError, PermissionError, UnidentifiedImageError, OSError) as exc:
        raise ImageProcessingError(f"无法读取图片：{source.name}") from exc


def create_preview(image: Image.Image, max_size: tuple[int, int] = (1200, 1200)) -> Image.Image:
    """Create a display-only thumbnail without modifying the original image."""

    preview = image.copy()
    preview.thumbnail(max_size, Image.Resampling.LANCZOS)
    return preview


def _foreground_mask_from_white(image: Image.Image, tolerance: int) -> Image.Image:
    """Build an L-mode mask where white is transparent and foreground is opaque.

    With a non-zero tolerance, only the very light edge interval is feathered.
    A tolerance of 12 means pure white maps to 0 alpha, values at or below 243
    map to full alpha, and the narrow interval between them is interpolated.
    Using the darkest RGB channel ensures a pixel is considered white only when
    all three channels are close to white.
    """

    if not 0 <= tolerance <= 255:
        raise ValueError("white tolerance must be between 0 and 255")

    red, green, blue, _ = image.convert("RGBA").split()
    darkest_channel = ImageChops.darker(ImageChops.darker(red, green), blue)

    if tolerance == 0:
        lookup = [0 if value == 255 else 255 for value in range(256)]
    else:
        lookup = [
            max(0, min(255, round((255 - value) * 255 / tolerance)))
            for value in range(256)
        ]
    return darkest_channel.point(lookup)


def fade_image(
    image: Image.Image,
    fade_percent: int | float,
    *,
    transparent_background: bool = False,
    white_tolerance: int = 12,
) -> Image.Image:
    """Return a faded RGBA image without changing its pixel dimensions.

    Normal mode blends RGB values toward white while retaining any alpha that
    already existed in the source. Transparent-background mode first converts
    white/near-white background pixels into alpha, then fades the remaining
    foreground by reducing its alpha. This gives a genuinely transparent PNG
    when saved instead of baking a checkerboard into the pixels.
    """

    if not 0 <= float(fade_percent) <= 100:
        raise ValueError("fade_percent must be between 0 and 100")

    rgba = image.convert("RGBA")
    fade_ratio = float(fade_percent) / 100.0

    if transparent_background:
        red, green, blue, source_alpha = rgba.split()
        foreground_mask = _foreground_mask_from_white(rgba, white_tolerance)
        output_alpha = ImageChops.multiply(source_alpha, foreground_mask)

        if fade_ratio > 0:
            remaining = 1.0 - fade_ratio
            output_alpha = output_alpha.point(lambda value: round(value * remaining))

        return Image.merge("RGBA", (red, green, blue, output_alpha))

    if fade_ratio == 0:
        return rgba.copy()

    source_rgb = rgba.convert("RGB")
    white = Image.new("RGB", rgba.size, "white")
    faded_rgb = Image.blend(source_rgb, white, fade_ratio)
    red, green, blue = faded_rgb.split()
    return Image.merge("RGBA", (red, green, blue, rgba.getchannel("A")))


def flatten_on_white(image: Image.Image) -> Image.Image:
    """Return an RGB copy composited on white, suitable for JPEG output."""

    rgba = image.convert("RGBA")
    background = Image.new("RGBA", rgba.size, "white")
    return Image.alpha_composite(background, rgba).convert("RGB")


def save_image(image: Image.Image, path: str | Path) -> Path:
    """Save as PNG or high-quality JPEG using an atomic same-folder replace."""

    destination = Path(path)
    suffix = destination.suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg"}:
        raise ImageProcessingError("输出格式必须是 PNG、JPG 或 JPEG。")

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.tmp")

    try:
        if suffix == ".png":
            image.convert("RGBA").save(temporary, format="PNG", optimize=True)
        else:
            flatten_on_white(image).save(
                temporary,
                format="JPEG",
                quality=95,
                subsampling=0,
                optimize=True,
            )
        os.replace(temporary, destination)
    except (PermissionError, OSError) as exc:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise ImageProcessingError(f"无法保存图片：{destination}") from exc

    return destination


def default_output_path(source_path: str | Path, *, png_only: bool = True) -> Path:
    """Return the default ``xxx_faded`` filename beside the source image."""

    source = Path(source_path)
    suffix = ".png" if png_only else source.suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg"}:
        suffix = ".png"
    return source.with_name(f"{source.stem}_faded{suffix}")
