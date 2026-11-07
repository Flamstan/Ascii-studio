"""Exporting ASCII art: TXT files and PNG images."""

import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Tuple, Union

from PIL import Image, ImageDraw, ImageFont

from ascii_studio import config
from ascii_studio.core.converter import AsciiResult

PathLike = Union[str, Path]
RGB = Tuple[int, int, int]

# Tried in order. Pillow also searches the system font folders for bare names.
_FONT_CANDIDATES = (
    "consola.ttf",
    "Consolas.ttf",
    "/System/Library/Fonts/Menlo.ttc",
    "Menlo.ttc",
    "DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "LiberationMono-Regular.ttf",
    "lucon.ttf",
    "cour.ttf",
)


class ExportError(Exception):
    """Raised when an export fails. The message is user-friendly."""


@dataclass(frozen=True)
class PngOptions:
    font_size: int
    background: RGB
    foreground: RGB
    use_image_colours: bool = False


# ----- colours --------------------------------------------------------------


def parse_colour(text: str) -> RGB:
    """Parse '#rgb' or '#rrggbb' (the '#' is optional)."""
    value = text.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    message = f"'{text.strip()}' is not a valid hex colour. Use the form #RRGGBB."
    if len(value) != 6:
        raise ValueError(message)
    try:
        return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]
    except ValueError:
        raise ValueError(message) from None


def to_hex(rgb: RGB) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


# ----- fonts and measuring --------------------------------------------------


@lru_cache(maxsize=8)
def load_font(size: int):
    for name in _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)  # Pillow >= 10.1
    except TypeError:  # pragma: no cover - older Pillow
        return ImageFont.load_default()


def _metrics(font) -> Tuple[float, int]:
    """(cell width, line height) in pixels."""
    cell_w = float(font.getlength("M"))
    try:
        ascent, descent = font.getmetrics()
        line_h = ascent + descent
    except AttributeError:  # bitmap fallback font
        line_h = font.getbbox("Mg")[3] + 2
    return max(cell_w, 1.0), max(int(line_h), 1)


def measure(result: AsciiResult, font_size: int) -> Tuple[int, int]:
    """Pixel size (width, height) of the PNG for the given font size."""
    font = load_font(font_size)
    cell_w, line_h = _metrics(font)
    margin = font_size
    width = math.ceil(result.columns * cell_w) + 2 * margin
    height = result.rows * line_h + 2 * margin
    return width, height


# ----- rendering and saving -------------------------------------------------


def render_png(result: AsciiResult, options: PngOptions) -> Image.Image:
    """Draw the ASCII art onto an RGB image."""
    width, height = measure(result, options.font_size)
    if width * height > config.MAX_PNG_PIXELS:
        raise ExportError(
            f"The PNG would be {width} x {height} px, which is too large.\n"
            "Lower the font size or the output width and try again."
        )

    font = load_font(options.font_size)
    cell_w, line_h = _metrics(font)
    margin = options.font_size

    try:
        image = Image.new("RGB", (width, height), options.background)
    except (MemoryError, ValueError) as exc:
        raise ExportError(f"Not enough memory to render the PNG.\n({exc})") from exc

    draw = ImageDraw.Draw(image)
    lines = result.text.split("\n")

    if options.use_image_colours and result.colours is not None:
        colours = result.colours.tolist()
        for r, line in enumerate(lines):
            y = margin + r * line_h
            for c, ch in enumerate(line):
                if ch == " ":
                    continue
                draw.text(
                    (margin + round(c * cell_w), y),
                    ch,
                    font=font,
                    fill=tuple(colours[r][c]),
                )
    else:
        for r, line in enumerate(lines):
            line = line.rstrip()
            if line:
                draw.text((margin, margin + r * line_h), line, font=font, fill=options.foreground)

    return image


def save_png(image: Image.Image, path: PathLike) -> None:
    try:
        image.save(path, "PNG")
    except (OSError, ValueError) as exc:
        raise ExportError(f"Could not save the PNG file.\n({exc})") from exc


def save_txt(text: str, path: PathLike) -> None:
    try:
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.write("\n")
    except OSError as exc:
        raise ExportError(f"Could not save the text file.\n({exc})") from exc