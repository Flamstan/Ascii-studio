"""ASCII preview panel: scrollable, read-only monospace text with zoom,
light/dark themes and optional per-character colour."""

from typing import Dict, List, Set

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


class AsciiPanel(Panel):
    def __init__(self, master) -> None:
        super().__init__(master, "ASCII Preview")
        self._font_size = config.PREVIEW_FONT_DEFAULT
        self._text = ""  # the real result (empty while showing the placeholder)
        self._tags: Set[str] = set()  # colour tags already configured

        # wrap="none" gives horizontal scrolling, which ASCII art needs.
        # A tiny requested size lets the grid, not the text, decide the layout.
        self.textbox = ctk.CTkTextbox(
            self.body,
            width=10,
            height=10,
            font=theme.mono(self._font_size),
            fg_color=theme.SURFACE_ALT,
            text_color=theme.ACCENT,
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

    # ----- theme ----------------------------------------------------------

    def set_theme(self, light: bool) -> None:
        """Switch between the dark terminal look and the light 'paper' look."""
        self.textbox.configure(
            fg_color=theme.LIGHT_BG if light else theme.SURFACE_ALT,
            text_color=theme.LIGHT_TEXT if light else theme.ACCENT,
        )

    # ----- colour ---------------------------------------------------------

    _TAG_CHUNK = 400  # index pairs per tag_add call
    _MIN_VISIBLE = 40  # dark theme: lift channels so near-black text stays readable

    def _tag_for(self, key: int, light: bool) -> str:
        """Tag name for a 12-bit (4 bits per channel) colour key; created on demand."""
        name = f"c{'l' if light else 'd'}{key:03x}"
        if name not in self._tags:
            r, g, b = ((key >> 8) & 15) * 17, ((key >> 4) & 15) * 17, (key & 15) * 17
            if not light:
                r, g, b = (max(c, self._MIN_VISIBLE) for c in (r, g, b))
            self.textbox._textbox.tag_configure(name, foreground=f"#{r:02x}{g:02x}{b:02x}")
            self._tags.add(name)
        return name

    def _apply_colours(self, colours: np.ndarray, light: bool) -> None:
        """Tint characters from an (rows, cols, 3) uint8 array."""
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
        for key, indices in ranges.items():
            tag = self._tag_for(key, light)
            step = self._TAG_CHUNK * 2
            for i in range(0, len(indices), step):
                tk_text.tag_add(tag, *indices[i:i + step])

    # ----- content --------------------------------------------------------

    def _set_textbox(self, text: str, colours=None, light: bool = False) -> None:
        self.textbox.configure(state="normal")
        self.textbox.delete("1.0", "end")
        self.textbox.insert("1.0", text)
        if colours is not None:
            self._apply_colours(colours, light)
        self.textbox.configure(state="disabled")

    def set_result(self, result: AsciiResult) -> None:
        self._text = result.text
        self.set_theme(result.light_theme)
        self._set_textbox(result.text, result.colours, result.light_theme)
        self.set_meta(f"{result.columns} x {result.rows} chars")

    def show_placeholder(self) -> None:
        self._text = ""
        self._set_textbox(PLACEHOLDER)
        self.set_meta("0 x 0 chars")

    def get_text(self) -> str:
        """The current ASCII output (empty if nothing has been converted)."""
        return self._text