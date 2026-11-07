"""Loading, validating and resizing images with Pillow."""

from dataclasses import dataclass
from pathlib import Path
from typing import Tuple, Union

from PIL import Image, ImageOps, UnidentifiedImageError

from ascii_studio import config

PathLike = Union[str, Path]


class ImageLoadError(Exception):
    """Raised when an image cannot be loaded. The message is user-friendly."""


@dataclass(frozen=True)
class ImageInfo:
    """Metadata about a loaded image."""

    path: Path
    format: str
    original_size: Tuple[int, int]
    working_size: Tuple[int, int]
    file_size: int  # bytes

    @property
    def name(self) -> str:
        return self.path.name

    @property
    def was_downscaled(self) -> bool:
        return self.working_size != self.original_size


@dataclass
class LoadedImage:
    """An RGB working copy of the image plus its metadata."""

    image: Image.Image
    info: ImageInfo


def is_supported(path: PathLike) -> bool:
    return Path(path).suffix.lower() in config.SUPPORTED_EXTENSIONS


def format_file_size(num_bytes: int) -> str:
    size = float(num_bytes)
    for unit in ("B", "KB", "MB"):
        if size < 1024:
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def _flatten_to_rgb(img: Image.Image) -> Image.Image:
    """Convert to RGB, compositing any transparency onto a solid background."""
    has_alpha = img.mode in ("RGBA", "LA", "PA") or (
        img.mode == "P" and "transparency" in img.info
    )
    if has_alpha:
        rgba = img.convert("RGBA")
        background = Image.new("RGB", rgba.size, config.TRANSPARENCY_BACKGROUND)
        background.paste(rgba, mask=rgba.getchannel("A"))
        return background
    return img.convert("RGB")


def load_image(path: PathLike) -> LoadedImage:
    """Load an image from disk.

    Raises ImageLoadError with a readable message on any failure.
    """
    path = Path(path)

    if not path.is_file():
        raise ImageLoadError(f"File not found:\n{path}")

    if not is_supported(path):
        supported = ", ".join(e.strip(".").upper() for e in config.SUPPORTED_EXTENSIONS)
        raise ImageLoadError(
            f"Unsupported file type '{path.suffix or 'none'}'.\nSupported formats: {supported}"
        )

    try:
        with Image.open(path) as source:
            fmt = source.format or path.suffix.lstrip(".").upper()
            source.load()  # force a full decode now so corruption shows up here
            oriented = ImageOps.exif_transpose(source)  # honour camera rotation
            image = _flatten_to_rgb(oriented)  # new object, safe after file closes
    except UnidentifiedImageError:
        raise ImageLoadError(
            "This file is not a valid image, or its format could not be recognised."
        ) from None
    except Image.DecompressionBombError:
        raise ImageLoadError(
            "This image is extremely large and was rejected for safety."
        ) from None
    except (OSError, SyntaxError, ValueError) as exc:
        raise ImageLoadError(
            f"The image appears to be corrupted or incomplete.\n({exc})"
        ) from exc

    original_size = image.size

    # Cap the working copy; thumbnail() preserves the aspect ratio in place.
    limit = config.MAX_WORKING_DIMENSION
    if max(image.size) > limit:
        image.thumbnail((limit, limit), Image.Resampling.LANCZOS)

    info = ImageInfo(
        path=path,
        format=fmt,
        original_size=original_size,
        working_size=image.size,
        file_size=path.stat().st_size,
    )
    return LoadedImage(image=image, info=info)


def fit_size(
    size: Tuple[int, int],
    box: Tuple[int, int],
    allow_upscale: bool = False,
) -> Tuple[int, int]:
    """Largest size with the same aspect ratio as ``size`` that fits in ``box``."""
    width, height = size
    box_w, box_h = box
    if width <= 0 or height <= 0 or box_w <= 0 or box_h <= 0:
        return (1, 1)

    scale = min(box_w / width, box_h / height)
    if not allow_upscale:
        scale = min(scale, 1.0)
    return (max(1, round(width * scale)), max(1, round(height * scale)))


def resize_to_fit(
    image: Image.Image,
    box: Tuple[int, int],
    allow_upscale: bool = False,
) -> Image.Image:
    """Return a resized copy of ``image`` that fits ``box`` and keeps its aspect ratio."""
    target = fit_size(image.size, box, allow_upscale)
    if target == image.size:
        return image
    return image.resize(target, Image.Resampling.LANCZOS)