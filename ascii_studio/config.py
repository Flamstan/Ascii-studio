"""Application-wide constants."""

APP_NAME = "ASCII Studio"

# Window geometry
DEFAULT_WIDTH = 1360
DEFAULT_HEIGHT = 820
MIN_WIDTH = 1000
MIN_HEIGHT = 640

# Layout
SIDEBAR_WIDTH = 300
HEADER_HEIGHT = 56
STATUSBAR_HEIGHT = 28

# Appearance
APPEARANCE_MODE = "dark"
COLOR_THEME = "green"

# Supported input formats
SUPPORTED_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")

# Images larger than this (longest side, in px) are downscaled after loading.
# The original dimensions are still reported to the user.
MAX_WORKING_DIMENSION = 2048

# Colour that transparent pixels are flattened onto (RGB)
TRANSPARENCY_BACKGROUND = (0, 0, 0)

# --- ASCII conversion -------------------------------------------------------

# Width / height of one character cell. Monospace glyphs are roughly twice as
# tall as they are wide, so 0.5 keeps the output proportions correct. If the
# preview looks stretched or squashed with your font, tune this (0.45 - 0.55).
CHAR_ASPECT_RATIO = 0.5

# Safety limit on the output width (the sidebar slider stops at 300)
MAX_OUTPUT_COLUMNS = 1000

# Density: number of ramp levels in use, from "sparsest + densest only" (1)
# up to the full character ramp (10).
DENSITY_MIN = 1
DENSITY_MAX = 10

# Brightness / contrast sliders run from -TONE_RANGE to +TONE_RANGE.
TONE_RANGE = 100

# --- Live updates -----------------------------------------------------------

# Wait this long after the last control change before re-converting.
LIVE_UPDATE_DELAY_MS = 150

# --- ASCII preview ----------------------------------------------------------
PREVIEW_FONT_DEFAULT = 9
PREVIEW_FONT_MIN = 4
PREVIEW_FONT_MAX = 24

# --- Export -----------------------------------------------------------------
PNG_FONT_DEFAULT = 14
PNG_FONT_MIN = 8
PNG_FONT_MAX = 40

# Refuse PNGs larger than this many pixels (RGB uses 3 bytes per pixel).
MAX_PNG_PIXELS = 80_000_000