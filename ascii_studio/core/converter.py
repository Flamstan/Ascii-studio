"""Image -> ASCII conversion.

Pipeline: resize to the character grid -> weighted grayscale brightness
(NumPy) -> map brightness to a character ramp -> join into text.
"""

from dataclasses import dataclass
from typing import Optional, Tuple

import numpy as np
from PIL import Image

from ascii_studio import config
from ascii_studio.core.charsets import DEFAULT_CHARSET, get_charset

# ITU-R BT.601 luma weights for R, G, B
LUMA_WEIGHTS = np.array([0.299, 0.587, 0.114], dtype=np.float32)


@dataclass(frozen=True)
class ConversionSettings:
    """Everything the converter needs. Step 5 adds more fields here."""

    width: int = 100  # output width in characters
    charset: str = DEFAULT_CHARSET
    char_aspect: float = config.CHAR_ASPECT_RATIO


@dataclass(frozen=True)
class AsciiResult:
    text: str
    columns: int
    rows: int
    charset: str


def calculate_output_size(
    image_size: Tuple[int, int],
    columns: int,
    char_aspect: float = config.CHAR_ASPECT_RATIO,
) -> Tuple[int, int]:
    """Grid size (columns, rows) that preserves the image's proportions.

    A character cell is taller than it is wide, so each row covers more image
    height than a column covers width. Hence the ``char_aspect`` factor.
    """
    width, height = image_size
    if width <= 0 or height <= 0:
        raise ValueError("The image has no pixels.")
    rows = round(height / width * columns * char_aspect)
    return columns, max(1, rows)


def resize_to_grid(image: Image.Image, columns: int, rows: int) -> Image.Image:
    """One pixel per character cell.

    BOX averages every source pixel in a cell, which is exactly the "average
    brightness of this cell" we want when shrinking. LANCZOS is better when
    enlarging a small image.
    """
    shrinking = columns <= image.width and rows <= image.height
    resample = Image.Resampling.BOX if shrinking else Image.Resampling.LANCZOS
    return image.resize((columns, rows), resample)


def compute_brightness(image: Image.Image) -> np.ndarray:
    """Per-pixel brightness (0-255) as a float32 array of shape (rows, columns)."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32)
    return rgb @ LUMA_WEIGHTS


def brightness_to_chars(brightness: np.ndarray, chars: str) -> np.ndarray:
    """Look up a character for every brightness value (vectorised)."""
    levels = len(chars)
    indices = np.rint(brightness / 255.0 * (levels - 1)).astype(np.intp)
    np.clip(indices, 0, levels - 1, out=indices)
    return np.array(list(chars))[indices]


def convert_image(
    image: Image.Image,
    settings: Optional[ConversionSettings] = None,
) -> AsciiResult:
    """Convert a Pillow image to ASCII art.

    Raises ValueError for invalid settings.
    """
    settings = settings or ConversionSettings()

    if not 1 <= settings.width <= config.MAX_OUTPUT_COLUMNS:
        raise ValueError(
            f"Width must be between 1 and {config.MAX_OUTPUT_COLUMNS} characters."
        )
    if settings.char_aspect <= 0:
        raise ValueError("Character aspect ratio must be positive.")

    charset = get_charset(settings.charset)
    columns, rows = calculate_output_size(image.size, settings.width, settings.char_aspect)

    rgb = image if image.mode == "RGB" else image.convert("RGB")
    small = resize_to_grid(rgb, columns, rows)
    grid = brightness_to_chars(compute_brightness(small), charset.chars)

    text = "\n".join("".join(row) for row in grid)
    return AsciiResult(text=text, columns=columns, rows=rows, charset=charset.name)