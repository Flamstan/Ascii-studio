"""ASCII preview panel: scrollable, read-only monospace text with zoom,
user-chosen colours and optional per-character colour."""

from typing import Dict, List, Optional, Set

import customtkinter as ctk
import numpy as np

from ascii_studio import config
from ascii_studio.core.converter import AsciiResult
from ascii_studio.ui import theme
from ascii_studio.ui.panel import Panel

PLACEHOLDER = r"""
    _    ____   ____ ___ ___
   / \  / ___| / ___|_ _|_ _|
  / _ \ \___ \| |    | | | |
 / ___ \ ___) | |___ | | | |
/_/   \_\____/ \____|___|___|

 > awaiting image input_
"""

_TAG_CHUNK = 400  # index pairs per tag_add call
_MIN_VISIBLE = 40  # on dark backgrounds, lift channels so near-black text stays readable


def _is_light(hex_colour: str) -> bool:
    """True if a '#rrggbb' background is light (perceived brightness > 140)."""
    try:
        r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    except ValueError:
        return False
    return 0.299 * r + 0.587 * g + 0.114 * b > 140


class AsciiPanel(Panel):
    def __init__(self, master) -> None:
        super().__init__(master, "ASCII Preview")
        self._font_size = config.PREVIEW_FONT_DEFAULT
        self._text = ""  # the real result (empty while showing the placeholder)
        self._colour_data: Optional[np.ndarray] = None
        self._bg = theme.SURFACE_ALT
        self._fg = theme.ACCENT
        self._light = False  # is the background light?
        self._tags: Set[str] = set()  # colour tags already configured

        # wrap="none" gives horizontal scrolling, which ASCII art needs.
        # A tiny requested size lets the grid, not the text, decide the layout.
        self.textbox = ctk.CTkTextbox(
            self.body,
            width=10,
            height=10,
            font=theme.mono(self._font_size),
            fg_color=self._bg,
            text_color=self._fg,
            border_width=0,
            corner_radius=6,
            wrap="none",
            scrollbar_button_color=theme.BORDER,
            scrollbar_button_hover_color=theme.ACCENT_DIM,
        )
        self.textbox.grid(row=0, column=0, sticky="nsew")

        self._build_zoom_bar()
        self.show_placeholder()

    # ----- zoom bar -------------------------------------------------------

    def _build_zoom_bar(self) -> None:
        bar = ctk.CTkFrame(self.body, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        bar.grid_columnconfigure(0, weight=1)

        self._zoom_label = ctk.CTkLabel(
            bar, text="", font=theme.mono(11), text_color=theme.TEXT_MUTED, anchor="w"
        )
        self._zoom_label.grid(row=0, column=0, sticky="ew")

        for column, (text, delta) in enumerate((("A-", -1), ("A+", 1)), start=1):
            ctk.CTkButton(
                bar,
                text=text,
                command=lambda d=delta: self._change_font(d),
                font=theme.mono(11, "bold"),
                fg_color="transparent",
                hover_color=theme.SURFACE,
                text_color=theme.ACCENT,
                border_color=theme.ACCENT_DIM,
                border_width=1,
                corner_radius=4,
                width=44,
                height=28,
            ).grid(row=0, column=column, padx=(6, 0))

        self._update_zoom_label()

    def _change_font(self, delta: int) -> None:
        size = min(config.PREVIEW_FONT_MAX, max(config.PREVIEW_FONT_MIN, self._font_size + delta))
        if size == self._font_size:
            return
        self._font_size = size
        self.textbox.configure(font=theme.mono(size))
        self._update_zoom_label()

    def _update_zoom_label(self) -> None:
        self._zoom_label.configure(text=f"Font size {self._font_size}  ·  scroll to pan")

    # ----- colours --------------------------------------------------------

    def set_colours(self, background: str, text: str) -> None:
        """Apply the user's background/text colours instantly (no re-conversion)."""
        self._bg, self._fg = background, text
        self.textbox.configure(fg_color=background, text_color=text)

        light = _is_light(background)
        if light != self._light:
            self._light = light
            # Per-character colours are adjusted for the background, so redraw them
            if self._colour_data is not None:
                self._set_textbox(self._text, self._colour_data)

    def _tag_for(self, key: int) -> str:
        """Tag name for a 12-bit (4 bits per channel) colour key; created on demand."""
        light = self._light
        name = f"c{'l' if light else 'd'}{key:03x}"
        if name not in self._tags:
            r, g, b = ((key >> 8) & 15) * 17, ((key >> 4) & 15) * 17, (key & 15) * 17
            if not light:
                r, g, b = (max(c, _MIN_VISIBLE) for c in (r, g, b))
            self.textbox._textbox.tag_configure(name, foreground=f"#{r:02x}{g:02x}{b:02x}")
            self._tags.add(name)
        return name

    def _apply_colours(self, colours: np.ndarray) -> None:
        """Tint characters from an (rows, cols, 3) uint8 array.

        Colours are quantised to 4 bits per channel, runs of equal colour are
        merged, and each colour tag is applied in chunked calls.
        """
        quantised = (colours >> 4).astype(np.uint16)
        keys = (quantised[..., 0] << 8) | (quantised[..., 1] << 4) | quantised[..., 2]
        rows, cols = keys.shape

        ranges: Dict[int, List[str]] = {}
        for r in range(rows):
            row = keys[r]
            change = np.flatnonzero(np.diff(row.astype(np.int32))) + 1
            starts = np.concatenate(([0], change))
            ends = np.concatenate((change, [cols]))
            for start, end in zip(starts.tolist(), ends.tolist()):
                bucket = ranges.setdefault(int(row[start]), [])
                bucket.append(f"{r + 1}.{start}")
                bucket.append(f"{r + 1}.{end}")

        tk_text = self.textbox._textbox
        step = _TAG_CHUNK * 2
        for key, indices in ranges.items():
            tag = self._tag_for(key)
            for i in range(0, len(indices), step):
                tk_text.tag_add(tag, *indices[i:i + step])

    # ----- content --------------------------------------------------------

    def _set_textbox(self, text: str, colours: Optional[np.ndarray] = None) -> None:
        self.textbox.configure(state="normal")
        self.textbox.delete("1.0", "end")
        self.textbox.insert("1.0", text)
        if colours is not None:
            self._apply_colours(colours)
        self.textbox.configure(state="disabled")

    def set_result(self, result: AsciiResult) -> None:
        self._text = result.text
        self._colour_data = result.colours
        self._set_textbox(result.text, result.colours)
        self.set_meta(f"{result.columns} x {result.rows} chars")

    def show_placeholder(self) -> None:
        self._text = ""
        self._colour_data = None
        self._set_textbox(PLACEHOLDER)
        self.set_meta("0 x 0 chars")

    def get_text(self) -> str:
        """The current ASCII output (empty if nothing has been converted)."""
        return self._text