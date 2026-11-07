"""Modal dialog for PNG export. Colours come from the sidebar / preview,
so only the size is chosen here."""

import tkinter as tk
from typing import Optional

import customtkinter as ctk

from ascii_studio import config
from ascii_studio.core.converter import AsciiResult
from ascii_studio.core.exporter import PngOptions, measure, parse_colour
from ascii_studio.ui import theme
from ascii_studio.ui.widgets import LabeledSlider, primary_button, secondary_button


class ExportDialog(ctk.CTkToplevel):
    """Collects the PNG font size. After ``wait_window``, read ``self.options``
    (None if the user cancelled)."""

    def __init__(self, master, result: AsciiResult, background: str, foreground: str) -> None:
        super().__init__(master)
        self.options: Optional[PngOptions] = None
        self._result = result
        self._background = parse_colour(background)
        self._foreground = parse_colour(foreground)
        self._colour_mode = result.colours is not None

        self.title("Export PNG")
        self.configure(fg_color=theme.BG)
        self.resizable(False, False)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Escape>", lambda _e: self.destroy())

        self.grid_columnconfigure(0, weight=1)
        self._build(background, foreground)
        self._center_over(master)
        self.after(120, self._grab)

    # ----- layout ---------------------------------------------------------

    def _build(self, background: str, foreground: str) -> None:
        pad = {"padx": 22}

        ctk.CTkLabel(
            self, text="> EXPORT PNG", font=theme.mono(13, "bold"),
            text_color=theme.ACCENT, anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(18, 8), **pad)

        note = (
            "Characters use the image's colours on your chosen background."
            if self._colour_mode
            else "Uses the text and background colours from the sidebar."
        )
        ctk.CTkLabel(
            self, text=note, font=theme.mono(11), text_color=theme.TEXT_MUTED,
            anchor="w", justify="left", wraplength=340,
        ).grid(row=1, column=0, sticky="ew", pady=(0, 12), **pad)

        self._sample = ctk.CTkLabel(
            self,
            text="@#%*+=-:. ASCII",
            font=theme.mono(16, "bold"),
            fg_color=background,
            text_color="#ffb347" if self._colour_mode else foreground,
            corner_radius=4,
            height=46,
        )
        self._sample.grid(row=2, column=0, sticky="ew", pady=(0, 12), **pad)

        self._size = LabeledSlider(
            self, "Font size", config.PNG_FONT_MIN, config.PNG_FONT_MAX,
            config.PNG_FONT_DEFAULT,
            steps=config.PNG_FONT_MAX - config.PNG_FONT_MIN,
            fmt="{:.0f} px", command=lambda _v: self._refresh(),
        )
        self._size.grid(row=3, column=0, sticky="ew", pady=(0, 6), **pad)

        self._dims = ctk.CTkLabel(
            self, text="", font=theme.mono(11), text_color=theme.TEXT_MUTED, anchor="w"
        )
        self._dims.grid(row=4, column=0, sticky="ew", pady=(0, 8), **pad)

        self._error = ctk.CTkLabel(
            self, text="", font=theme.mono(11), text_color=theme.ERROR,
            anchor="w", justify="left", wraplength=340,
        )
        self._error.grid(row=5, column=0, sticky="ew", **pad)

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=6, column=0, sticky="ew", pady=(8, 20), **pad)
        buttons.grid_columnconfigure((0, 1), weight=1, uniform="b")
        secondary_button(buttons, "CANCEL", self.destroy).grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        primary_button(buttons, "SAVE PNG...", self._on_save).grid(
            row=0, column=1, sticky="ew", padx=(6, 0)
        )

        self._refresh()

    def _center_over(self, master) -> None:
        self.update_idletasks()
        w, h = self.winfo_reqwidth(), self.winfo_reqheight()
        x = master.winfo_rootx() + (master.winfo_width() - w) // 2
        y = master.winfo_rooty() + (master.winfo_height() - h) // 2
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    def _grab(self) -> None:
        try:
            self.grab_set()
            self.focus_set()
        except tk.TclError:
            pass  # window not viewable yet; the dialog still works

    # ----- behaviour ------------------------------------------------------

    def _size_px(self):
        size = int(round(self._size.get()))
        width, height = measure(self._result, size)
        return size, width, height

    def _refresh(self) -> None:
        _size, width, height = self._size_px()
        too_big = width * height > config.MAX_PNG_PIXELS
        self._dims.configure(
            text=f"Output: {width} x {height} px" + ("  (too large)" if too_big else ""),
            text_color=theme.ERROR if too_big else theme.TEXT_MUTED,
        )

    def _on_save(self) -> None:
        size, width, height = self._size_px()
        if width * height > config.MAX_PNG_PIXELS:
            self._error.configure(
                text="That size is too large. Lower the font size or the output width."
            )
            return

        self.options = PngOptions(
            font_size=size,
            background=self._background,
            foreground=self._foreground,
            use_image_colours=self._colour_mode,
        )
        self.destroy()