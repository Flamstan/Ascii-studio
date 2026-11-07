"""Modal dialog with the PNG export options."""

import tkinter as tk
from tkinter import colorchooser
from typing import Callable, Optional

import customtkinter as ctk

from ascii_studio import config
from ascii_studio.core.converter import AsciiResult
from ascii_studio.core.exporter import PngOptions, measure, parse_colour, to_hex
from ascii_studio.ui import theme
from ascii_studio.ui.widgets import LabeledSlider, primary_button, secondary_button

# name -> (background, text)
PRESETS = {
    "Terminal green": ("#0a0f0a", "#33ff66"),
    "White on black": ("#000000", "#ffffff"),
    "Black on white": ("#ffffff", "#000000"),
    "Amber": ("#1a1000", "#ffb000"),
    "Paper": ("#f2f0e6", "#16210f"),
}
CUSTOM = "Custom"


class ColourField(ctk.CTkFrame):
    """Label + live swatch + hex entry + colour-picker button."""

    def __init__(self, master, label: str, value: str, command: Callable[[], None]) -> None:
        super().__init__(master, fg_color="transparent")
        self._command = command
        self.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(
            self, text=label, width=90, anchor="w", font=theme.mono(12), text_color=theme.TEXT
        ).grid(row=0, column=0)

        self._swatch = ctk.CTkFrame(
            self, width=28, height=28, corner_radius=4, border_width=1, border_color=theme.BORDER
        )
        self._swatch.grid(row=0, column=1, padx=(0, 8))

        self._var = ctk.StringVar(value=value)
        self._entry = ctk.CTkEntry(
            self,
            textvariable=self._var,
            width=100,
            font=theme.mono(12),
            fg_color=theme.SURFACE_ALT,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
        )
        self._entry.grid(row=0, column=2)

        self._pick = ctk.CTkButton(
            self,
            text="PICK",
            command=self._on_pick,
            width=56,
            height=28,
            font=theme.mono(11, "bold"),
            fg_color="transparent",
            hover_color=theme.SURFACE,
            text_color=theme.ACCENT,
            border_color=theme.ACCENT_DIM,
            border_width=1,
            corner_radius=4,
        )
        self._pick.grid(row=0, column=3, padx=(8, 0), sticky="w")

        self._var.trace_add("write", lambda *_: self._on_edit())
        self._on_edit()

    def get(self):
        return parse_colour(self._var.get())

    def set(self, value: str) -> None:
        self._var.set(value)

    def set_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        self._entry.configure(state=state)
        self._pick.configure(state=state)

    def _on_edit(self) -> None:
        try:
            rgb = self.get()
        except ValueError:
            self._entry.configure(border_color=theme.ERROR)
            return
        self._entry.configure(border_color=theme.BORDER)
        self._swatch.configure(fg_color=to_hex(rgb))
        self._command()

    def _on_pick(self) -> None:
        try:
            current = to_hex(self.get())
        except ValueError:
            current = "#000000"
        _rgb, chosen = colorchooser.askcolor(
            color=current, parent=self.winfo_toplevel(), title="Choose colour"
        )
        if chosen:
            self._var.set(chosen)


class ExportDialog(ctk.CTkToplevel):
    """Collects PNG options. After ``wait_window``, read ``self.options``
    (None if the user cancelled)."""

    def __init__(self, master, result: AsciiResult) -> None:
        super().__init__(master)
        self.options: Optional[PngOptions] = None
        self._result = result
        self._applying_preset = False

        self.title("Export PNG")
        self.configure(fg_color=theme.BG)
        self.resizable(False, False)
        self.transient(master)
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Escape>", lambda _e: self.destroy())

        self.grid_columnconfigure(0, weight=1)
        self._build(result)
        self._center_over(master)
        self.after(120, self._grab)

    # ----- layout ---------------------------------------------------------

    def _build(self, result: AsciiResult) -> None:
        pad = {"padx": 22}
        default = "Paper" if result.light_theme else "Terminal green"
        bg, fg = PRESETS[default]

        ctk.CTkLabel(
            self, text="> EXPORT PNG", font=theme.mono(13, "bold"),
            text_color=theme.ACCENT, anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(18, 12), **pad)

        preset_row = ctk.CTkFrame(self, fg_color="transparent")
        preset_row.grid(row=1, column=0, sticky="ew", pady=(0, 10), **pad)
        ctk.CTkLabel(
            preset_row, text="Preset", width=90, anchor="w",
            font=theme.mono(12), text_color=theme.TEXT,
        ).pack(side="left")
        self._preset = ctk.CTkOptionMenu(
            preset_row,
            values=list(PRESETS) + [CUSTOM],
            command=self._on_preset,
            font=theme.mono(12),
            dropdown_font=theme.mono(12),
            fg_color=theme.SURFACE_ALT,
            button_color=theme.BORDER,
            button_hover_color=theme.ACCENT_DIM,
            dropdown_fg_color=theme.SURFACE,
            dropdown_hover_color=theme.BORDER,
            dropdown_text_color=theme.TEXT,
            text_color=theme.TEXT,
            width=170,
        )
        self._preset.set(default)
        self._preset.pack(side="left")

        self._bg = ColourField(self, "Background", bg, self._on_colour_edit)
        self._bg.grid(row=2, column=0, sticky="ew", pady=(0, 8), **pad)
        self._fg = ColourField(self, "Text", fg, self._on_colour_edit)
        self._fg.grid(row=3, column=0, sticky="ew", pady=(0, 10), **pad)

        has_colours = result.colours is not None
        self._use_colours = ctk.CTkSwitch(
            self,
            text="Use image colours" if has_colours else "Use image colours (Colour mode only)",
            command=self._on_colour_mode,
            font=theme.mono(12),
            text_color=theme.TEXT,
            fg_color=theme.BORDER,
            progress_color=theme.ACCENT_DIM,
            button_color=theme.ACCENT,
            button_hover_color=theme.ACCENT_HOVER,
        )
        if has_colours:
            self._use_colours.select()
        else:
            self._use_colours.configure(state="disabled")
        self._use_colours.grid(row=4, column=0, sticky="w", pady=(0, 12), **pad)

        self._size = LabeledSlider(
            self, "Font size", config.PNG_FONT_MIN, config.PNG_FONT_MAX,
            config.PNG_FONT_DEFAULT,
            steps=config.PNG_FONT_MAX - config.PNG_FONT_MIN,
            fmt="{:.0f} px", command=lambda _v: self._refresh(),
        )
        self._size.grid(row=5, column=0, sticky="ew", pady=(0, 6), **pad)

        self._dims = ctk.CTkLabel(
            self, text="", font=theme.mono(11), text_color=theme.TEXT_MUTED, anchor="w"
        )
        self._dims.grid(row=6, column=0, sticky="ew", pady=(0, 10), **pad)

        self._sample = ctk.CTkLabel(
            self, text="@#%*+=-:. ASCII", font=theme.mono(16, "bold"),
            corner_radius=4, height=46,
        )
        self._sample.grid(row=7, column=0, sticky="ew", pady=(0, 8), **pad)

        self._error = ctk.CTkLabel(
            self, text="", font=theme.mono(11), text_color=theme.ERROR,
            anchor="w", justify="left", wraplength=360,
        )
        self._error.grid(row=8, column=0, sticky="ew", **pad)

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=9, column=0, sticky="ew", pady=(8, 20), **pad)
        buttons.grid_columnconfigure((0, 1), weight=1, uniform="b")
        secondary_button(buttons, "CANCEL", self.destroy).grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        primary_button(buttons, "SAVE PNG...", self._on_save).grid(
            row=0, column=1, sticky="ew", padx=(6, 0)
        )

        self._on_colour_mode()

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

    @property
    def _colour_mode(self) -> bool:
        return self._result.colours is not None and bool(self._use_colours.get())

    def _on_preset(self, name: str) -> None:
        if name not in PRESETS:
            return
        bg, fg = PRESETS[name]
        self._applying_preset = True
        try:
            self._bg.set(bg)
            self._fg.set(fg)
        finally:
            self._applying_preset = False
        self._refresh()

    def _on_colour_edit(self) -> None:
        if not self._applying_preset and hasattr(self, "_preset"):
            self._preset.set(CUSTOM)
        if hasattr(self, "_sample"):
            self._refresh()

    def _on_colour_mode(self) -> None:
        self._fg.set_enabled(not self._colour_mode)
        self._refresh()

    def _refresh(self) -> None:
        """Update the sample strip and the pixel-size estimate."""
        try:
            bg = to_hex(self._bg.get())
            fg = to_hex(self._fg.get())
        except ValueError:
            return
        sample_fg = "#ffb347" if self._colour_mode else fg
        self._sample.configure(fg_color=bg, text_color=sample_fg)

        size = int(round(self._size.get()))
        width, height = measure(self._result, size)
        too_big = width * height > config.MAX_PNG_PIXELS
        self._dims.configure(
            text=f"Output: {width} x {height} px" + ("  (too large)" if too_big else ""),
            text_color=theme.ERROR if too_big else theme.TEXT_MUTED,
        )

    def _on_save(self) -> None:
        try:
            background = self._bg.get()
            foreground = self._fg.get()
        except ValueError as exc:
            self._error.configure(text=str(exc))
            return

        size = int(round(self._size.get()))
        width, height = measure(self._result, size)
        if width * height > config.MAX_PNG_PIXELS:
            self._error.configure(
                text="That size is too large. Lower the font size or the output width."
            )
            return

        self.options = PngOptions(
            font_size=size,
            background=background,
            foreground=foreground,
            use_image_colours=self._colour_mode,
        )
        self.destroy()