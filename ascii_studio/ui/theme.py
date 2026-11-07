"""Colour palette and fonts for the retro-terminal look."""

import sys

# Palette: near-black green background, phosphor-green accent
BG = "#0a0f0a"
SURFACE = "#111a11"
SURFACE_ALT = "#0d140d"
BORDER = "#1f3a1f"
ACCENT = "#33ff66"
ACCENT_HOVER = "#5dff85"
ACCENT_DIM = "#1f9940"
TEXT = "#c8f7d0"
TEXT_MUTED = "#6b8f72"
WARNING = "#ffcc33"
ERROR = "#ff5555"

# ASCII output on a light background ("paper" theme)
LIGHT_BG = "#f2f0e6"
LIGHT_TEXT = "#16210f"

if sys.platform.startswith("win"):
    MONO_FAMILY = "Consolas"
elif sys.platform == "darwin":
    MONO_FAMILY = "Menlo"
else:
    MONO_FAMILY = "DejaVu Sans Mono"


def mono(size: int = 12, weight: str = "normal") -> tuple:
    """Return a Tk font tuple using the platform's monospace font."""
    return (MONO_FAMILY, size, weight)