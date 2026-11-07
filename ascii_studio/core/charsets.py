"""Character sets used to turn brightness into text.

Every ramp is ordered from the *sparsest* glyph (least "ink") to the
*densest*. The converter maps dark pixels to the first character and bright
pixels to the last, which looks right when light text is shown on a dark
background.
"""

from dataclasses import dataclass
from typing import Dict, List

# Classic 70-level ramp, listed from densest to sparsest and reversed below.
_DETAILED_DENSE_TO_SPARSE = r"""$@B%8&WM#*oahkbdpqwmZO0QLCJUYXzcvunxrjft/\|()1{}[]?-_+~<>i!lI;:,"^`'. """


@dataclass(frozen=True)
class CharSet:
    name: str
    chars: str  # sparsest -> densest
    description: str

    def __post_init__(self) -> None:
        if len(self.chars) < 2:
            raise ValueError(f"Character set '{self.name}' needs at least 2 characters.")


_CHARSETS = (
    CharSet("Standard", " .:-=+*#%@", "10 levels, a balanced everyday ramp"),
    CharSet("Detailed", _DETAILED_DENSE_TO_SPARSE[::-1], "70 levels, smooth gradients"),
    CharSet("Blocks", " ░▒▓█", "Unicode shade blocks, solid and bold"),
    CharSet("Minimal", " .:*#", "5 levels, clean and graphic"),
    CharSet("Binary", "01", "Just zeros and ones"),
)

CHARACTER_SETS: Dict[str, CharSet] = {cs.name: cs for cs in _CHARSETS}
DEFAULT_CHARSET = "Standard"


def charset_names() -> List[str]:
    """Names in display order, for the sidebar menu."""
    return list(CHARACTER_SETS)


def get_charset(name: str) -> CharSet:
    try:
        return CHARACTER_SETS[name]
    except KeyError:
        raise ValueError(f"Unknown character set: '{name}'.") from None