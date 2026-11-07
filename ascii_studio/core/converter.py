"""Image -> ASCII conversion.

Pipeline: resize to the character grid -> brightness/contrast (NumPy) ->
weighted grayscale -> optional invert -> map to a character ramp -> text.
"""

from dataclasses import dataclass
from typing import Optional, Tuple

import numpy as np
from PIL import Image

from ascii_studio import config
from ascii_studio.core.charsets import DEFAULT_CHARSET, get_charset

# ITU-R BT.601 luma weights for R, G, B
LUMA_WEIGHTS = np.array([0.299, 0.587, 0.114], dtype=np.float32)

# Slider value 100 maps to this much on the classic 0-255 contrast scale.
# (The full 255 turns every image into pure black and white.)
_CONTRAST_SCALE = 2.0
# Slider value 100 shifts brightness by a full 255 levels.
_BRIGHTNESS_SCALE = 255.0 / config.TONE_RANGE


@dataclass(frozen=True)
class ConversionSettings:
    """Everything the converter needs."""

    width: int = 100  # output width in characters
    charset: str = DEFAULT_CHARSET
    density: int = config.DENSITY_MAX  # ramp levels in use (1-10)
    brightness: int = 0  # -100 .. +100
    contrast: int = 0  # -100 .. +100
    invert: bool = False
    light_theme: bool = False  # output is meant for a light background
    colour: bool = False  # keep per-character colours
    char_aspect: float = config.CHAR_ASPECT_RATIO


@dataclass(frozen=True, eq=False)
class AsciiResult:
    text: str
    columns: int
    rows: int
    charset: str
    # (rows, columns, 3) uint8 array in colour mode, otherwise None
    colours: Optional[np.ndarray] = None
    light_theme: bool = False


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


def apply_tone(pixels: np.ndarray, brightness: int, contrast: int) -> np.ndarray:
    """Apply contrast (around mid-grey) then brightness to float RGB pixels.

    Uses the standard contrast-correction factor
    ``f = 259 (C + 255) / (255 (259 - C))``. Returns values clipped to 0-255.
    """
    if contrast:
        c = contrast / config.TONE_RANGE * 255.0 * (_CONTRAST_SCALE / 2.55) / 1.0
        c = max(-255.0, min(255.0, c))
        factor = (259.0 * (c + 255.0)) / (255.0 * (259.0 - c))
        pixels = (pixels - 128.0) * factor + 128.0
    if brightness:
        pixels = pixels + brightness * _BRIGHTNESS_SCALE
    return np.clip(pixels, 0.0, 255.0)


def compute_brightness(pixels: np.ndarray) -> np.ndarray:
    """Per-pixel brightness (0-255) from an (rows, columns, 3) RGB array."""
    return pixels @ LUMA_WEIGHTS


def ramp_for_density(chars: str, density: int) -> str:
    """Pick ``density``-dependent levels from a ramp, evenly spaced.

    Density 10 keeps the whole ramp. Lower values keep fewer levels but always
    keep the sparsest and the densest character.
    """
    total = len(chars)
    if total <= 2:
        return chars

    span = config.DENSITY_MAX - config.DENSITY_MIN
    fraction = (density - config.DENSITY_MIN) / span
    levels = max(2, round(2 + (total - 2) * fraction))
    if levels >= total:
        return chars

    indices = np.linspace(0, total - 1, levels).round().astype(int)
    return "".join(chars[i] for i in indices)


def brightness_to_chars(brightness: np.ndarray, chars: str) -> np.ndarray:
    """Look up a character for every brightness value (vectorised)."""
    levels = len(chars)
    indices = np.rint(brightness / 255.0 * (levels - 1)).astype(np.intp)
    np.clip(indices, 0, levels - 1, out=indices)
    return np.array(list(chars))[indices]


def _validate(settings: ConversionSettings) -> None:
    if not 1 <= settings.width <= config.MAX_OUTPUT_COLUMNS:
        raise ValueError(
            f"Width must be between 1 and {config.MAX_OUTPUT_COLUMNS} characters."
        )
    if not config.DENSITY_MIN <= settings.density <= config.DENSITY_MAX:
        raise ValueError(
            f"Density must be between {config.DENSITY_MIN} and {config.DENSITY_MAX}."
        )
    limit = config.TONE_RANGE
    if not -limit <= settings.brightness <= limit:
        raise ValueError(f"Brightness must be between -{limit} and {limit}.")
    if not -limit <= settings.contrast <= limit:
        raise ValueError(f"Contrast must be between -{limit} and {limit}.")
    if settings.char_aspect <= 0:
        raise ValueError("Character aspect ratio must be positive.")


def convert_image(
    image: Image.Image,
    settings: Optional[ConversionSettings] = None,
) -> AsciiResult:
    """Convert a Pillow image to ASCII art.

    Raises ValueError for invalid settings.
    """
    settings = settings or ConversionSettings()
    _validate(settings)

    charset = get_charset(settings.charset)
    columns, rows = calculate_output_size(image.size, settings.width, settings.char_aspect)

    rgb = image if image.mode == "RGB" else image.convert("RGB")
    small = resize_to_grid(rgb, columns, rows)

    pixels = np.asarray(small, dtype=np.float32)
    pixels = apply_tone(pixels, settings.brightness, settings.contrast)
    brightness = compute_brightness(pixels)

    # Dense glyphs look bright on a dark background but dark on a light one,
    # so the light theme flips the mapping. Combined with the Invert switch
    # this is an XOR: Light + Invert gives the dark-theme mapping again.
    if settings.invert != settings.light_theme:
        brightness = 255.0 - brightness

    ramp = ramp_for_density(charset.chars, settings.density)
    grid = brightness_to_chars(brightness, ramp)
    text = "\n".join("".join(row) for row in grid)

    colours = np.rint(pixels).astype(np.uint8) if settings.colour else None

    return AsciiResult(
        text=text,
        columns=columns,
        rows=rows,
        charset=charset.name,
        colours=colours,
        light_theme=settings.light_theme,
    )