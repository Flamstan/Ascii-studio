"""Settings sidebar. Every control reports changes through ``on_change``;
colour edits report through ``on_colours_change`` (no re-conversion needed)."""

from tkinter import colorchooser
from typing import Callable, Tuple

import customtkinter as ctk

from ascii_studio import config
from ascii_studio.core.charsets import DEFAULT_CHARSET, charset_names
from ascii_studio.core.converter import ConversionSettings
from ascii_studio.core.exporter import parse_colour, to_hex
from ascii_studio.ui import theme
from ascii_studio.ui.widgets import (
    LabeledSlider,
    primary_button,
    section_label,
    small_button,
)

# name -> (background, text)
PRESETS = {
    "Terminal green": ("#0d140d", "#33ff66"),
    "White on black": ("#000000", "#ffffff"),
    "Black on white": ("#ffffff", "#000000"),
    "Amber": ("#1a1000", "#ffb000"),
    "Paper": (theme.LIGHT_BG, theme.LIGHT_TEXT),
}
CUSTOM = "Custom"

DEFAULTS = {
    "width": 100,
    "density": config.DENSITY_MAX,  # full ramp
    "charset": DEFAULT_CHARSET,
    "brightness": 0,
    "contrast": 0,
    "invert": False,
    "theme": "Dark",
    "colour": "Mono",
    "preset": "Terminal green",
}


class ColourRow(ctk.CTkFrame):
    """Label + clickable swatch + hex entry. Calls ``command`` on every valid edit."""

    def __init__(self, master, label: str, value: str, command: Callable[[], None]) -> None:
        super().__init__(master, fg_color="transparent")
        self._command = command
        self._value = value
        self._silent = False
        self.grid_columnconfigure(2, weight=1)

        ctk.CTkLabel(
            self, text=label, width=78, anchor="w",
            font=theme.mono(12), text_color=theme.TEXT,
        ).grid(row=0, column=0)

        self._swatch = ctk.CTkButton(
            self,
            text="",
            width=30,
            height=28,
            corner_radius=4,
            border_width=1,
            border_color=theme.ACCENT_DIM,
            fg_color=value,
            hover_color=value,
            command=self._pick,
        )
        self._swatch.grid(row=0, column=1, padx=(0, 8))

        self._var = ctk.StringVar(value=value)
        self._entry = ctk.CTkEntry(
            self,
            textvariable=self._var,
            height=28,
            font=theme.mono(12),
            fg_color=theme.SURFACE_ALT,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
        )
        self._entry.grid(row=0, column=2, sticky="ew")
        self._var.trace_add("write", lambda *_: self._on_edit())

    @property
    def value(self) -> str:
        """The last valid colour as '#rrggbb'."""
        return self._value

    def set(self, value: str) -> None:
        """Change the colour without notifying ``command``."""
        self._silent = True
        try:
            self._var.set(value)
        finally:
            self._silent = False
        self._show(value)

    def _show(self, value: str) -> None:
        self._value = value
        self._swatch.configure(fg_color=value, hover_color=value)
        self._entry.configure(border_color=theme.BORDER)

    def _on_edit(self) -> None:
        if self._silent:
            return
        try:
            value = to_hex(parse_colour(self._var.get()))
        except ValueError:
            self._entry.configure(border_color=theme.ERROR)  # keep the last valid colour
            return
        self._show(value)
        self._command()

    def _pick(self) -> None:
        _rgb, chosen = colorchooser.askcolor(
            color=self._value, parent=self.winfo_toplevel(), title="Choose colour"
        )
        if chosen:
            self._var.set(chosen)  # triggers _on_edit


class Sidebar(ctk.CTkFrame):
    def __init__(
        self,
        master,
        on_convert: Callable[[], None],
        on_reset: Callable[[], None],
        on_change: Callable[[], None],
        on_colours_change: Callable[[], None],
        on_copy: Callable[[], None],
        on_save_txt: Callable[[], None],
        on_save_png: Callable[[], None],
        on_new_image: Callable[[], None],
    ) -> None:
        super().__init__(
            master,
            width=config.SIDEBAR_WIDTH,
            fg_color=theme.SURFACE,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=6,
        )
        self._on_change = on_change
        self._on_colours_change = on_colours_change

        # Keep the fixed width regardless of the content's requested size
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            self,
            text="> SETTINGS",
            font=theme.mono(12, "bold"),
            text_color=theme.ACCENT,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 6))

        self._scroll = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            scrollbar_button_color=theme.BORDER,
            scrollbar_button_hover_color=theme.ACCENT_DIM,
        )
        self._scroll.grid(row=1, column=0, sticky="nsew", padx=(6, 2))
        self._scroll.grid_columnconfigure(0, weight=1)

        self._row = 0
        self._build_controls()
        self._build_footer(
            on_convert, on_reset, on_copy, on_save_txt, on_save_png, on_new_image
        )

    # ----- layout helpers -------------------------------------------------

    def _add(self, widget, pady=(0, 12)) -> None:
        widget.grid(row=self._row, column=0, sticky="ew", padx=8, pady=pady)
        self._row += 1

    def _add_section(self, title: str) -> None:
        self._add(section_label(self._scroll, title), pady=(10, 8))

    def _changed(self, *_args) -> None:
        """Change callback for controls that affect the conversion."""
        self._on_change()

    # ----- controls -------------------------------------------------------

    def _build_controls(self) -> None:
        tone = config.TONE_RANGE

        # Output
        self._add_section("Output")
        self.width_slider = LabeledSlider(
            self._scroll, "Width", 20, 300, DEFAULTS["width"],
            steps=280, fmt="{:.0f} ch", command=self._changed,
        )
        self._add(self.width_slider)
        self.density_slider = LabeledSlider(
            self._scroll, "Density", config.DENSITY_MIN, config.DENSITY_MAX,
            DEFAULTS["density"], steps=config.DENSITY_MAX - config.DENSITY_MIN,
            fmt="{:.0f}", command=self._changed,
        )
        self._add(self.density_slider)

        # Character set
        self._add_section("Character set")
        self.charset_menu = self._option_menu(charset_names(), self._changed)
        self.charset_menu.set(DEFAULTS["charset"])
        self._add(self.charset_menu)

        # Tone
        self._add_section("Tone")
        self.brightness_slider = LabeledSlider(
            self._scroll, "Brightness", -tone, tone, DEFAULTS["brightness"],
            steps=2 * tone, fmt="{:+.0f}", command=self._changed,
        )
        self._add(self.brightness_slider)
        self.contrast_slider = LabeledSlider(
            self._scroll, "Contrast", -tone, tone, DEFAULTS["contrast"],
            steps=2 * tone, fmt="{:+.0f}", command=self._changed,
        )
        self._add(self.contrast_slider)
        self.invert_switch = ctk.CTkSwitch(
            self._scroll,
            text="Invert brightness",
            command=self._changed,
            font=theme.mono(12),
            text_color=theme.TEXT,
            fg_color=theme.BORDER,
            progress_color=theme.ACCENT_DIM,
            button_color=theme.ACCENT,
            button_hover_color=theme.ACCENT_HOVER,
        )
        self._add(self.invert_switch)

        # Appearance
        self._add_section("Appearance")
        self.theme_selector = self._segmented(
            ["Dark", "Light"], DEFAULTS["theme"], self._on_theme_changed
        )
        self._add(self.theme_selector, pady=(0, 8))
        self.colour_selector = self._segmented(
            ["Mono", "Colour"], DEFAULTS["colour"], self._on_colour_mode_changed
        )
        self._add(self.colour_selector, pady=(0, 12))

        self.preset_menu = self._option_menu(list(PRESETS) + [CUSTOM], self._on_preset)
        self.preset_menu.set(DEFAULTS["preset"])
        self._add(self.preset_menu, pady=(0, 8))

        bg, fg = PRESETS[DEFAULTS["preset"]]
        self.bg_row = ColourRow(self._scroll, "Background", bg, self._on_colour_edit)
        self._add(self.bg_row, pady=(0, 8))
        self.fg_row = ColourRow(self._scroll, "Text", fg, self._on_colour_edit)
        self._add(self.fg_row)

    def _option_menu(self, values: list, command) -> ctk.CTkOptionMenu:
        return ctk.CTkOptionMenu(
            self._scroll,
            values=values,
            command=command,
            font=theme.mono(12),
            dropdown_font=theme.mono(12),
            fg_color=theme.SURFACE_ALT,
            button_color=theme.BORDER,
            button_hover_color=theme.ACCENT_DIM,
            dropdown_fg_color=theme.SURFACE,
            dropdown_hover_color=theme.BORDER,
            dropdown_text_color=theme.TEXT,
            text_color=theme.TEXT,
            corner_radius=4,
        )

    def _segmented(self, values: list, default: str, command) -> ctk.CTkSegmentedButton:
        seg = ctk.CTkSegmentedButton(
            self._scroll,
            values=values,
            command=command,
            font=theme.mono(12),
            fg_color=theme.SURFACE_ALT,
            selected_color=theme.ACCENT_DIM,
            selected_hover_color=theme.ACCENT,
            unselected_color=theme.SURFACE_ALT,
            unselected_hover_color=theme.BORDER,
            text_color=theme.TEXT,
            corner_radius=4,
        )
        seg.set(default)
        return seg

    def _build_footer(
        self, on_convert, on_reset, on_copy, on_save_txt, on_save_png, on_new_image
    ) -> None:
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=2, column=0, sticky="ew", padx=14, pady=(6, 14))
        footer.grid_columnconfigure(0, weight=1)

        primary_button(footer, "CONVERT", on_convert).grid(row=0, column=0, sticky="ew")

        def button_row(row: int, buttons) -> None:
            frame = ctk.CTkFrame(footer, fg_color="transparent")
            frame.grid(row=row, column=0, sticky="ew", pady=(8, 0))
            last = len(buttons) - 1
            frame.grid_columnconfigure(tuple(range(len(buttons))), weight=1, uniform="row")
            for col, (text, command) in enumerate(buttons):
                small_button(frame, text, command).grid(
                    row=0, column=col, sticky="ew",
                    padx=(0 if col == 0 else 3, 0 if col == last else 3),
                )

        button_row(1, (("COPY", on_copy), ("TXT", on_save_txt), ("PNG", on_save_png)))
        button_row(2, (("RESET", on_reset), ("NEW IMAGE", on_new_image)))

    # ----- appearance handlers --------------------------------------------

    def _apply_preset(self, name: str) -> None:
        """Set the preset menu and both colour fields, without notifying."""
        self.preset_menu.set(name)
        if name in PRESETS:
            bg, fg = PRESETS[name]
            self.bg_row.set(bg)
            self.fg_row.set(fg)

    def _on_preset(self, name: str) -> None:
        if name not in PRESETS:
            return
        self._apply_preset(name)
        self._on_colours_change()

    def _on_colour_edit(self) -> None:
        self.preset_menu.set(CUSTOM)
        self._on_colours_change()

    def _on_theme_changed(self, value: str) -> None:
        """Light/Dark flips the ramp (via on_change) and resets to a matching preset."""
        self._apply_preset("Paper" if value == "Light" else "Terminal green")
        self._changed()

    def _on_colour_mode_changed(self, value: str) -> None:
        self._update_text_row()
        self._changed()

    def _update_text_row(self) -> None:
        """In colour mode characters use the image's colours, so hide the Text field."""
        if self.colour_selector.get() == "Colour":
            self.fg_row.grid_remove()
        else:
            self.fg_row.grid()

    # ----- public API -----------------------------------------------------

    def get_output_colours(self) -> Tuple[str, str]:
        """(background, text) as '#rrggbb' strings."""
        return self.bg_row.value, self.fg_row.value

    def get_settings(self) -> ConversionSettings:
        """Read the current controls into a settings object for the converter."""
        return ConversionSettings(
            width=int(round(self.width_slider.get())),
            charset=self.charset_menu.get(),
            density=int(round(self.density_slider.get())),
            brightness=int(round(self.brightness_slider.get())),
            contrast=int(round(self.contrast_slider.get())),
            invert=bool(self.invert_switch.get()),
            light_theme=self.theme_selector.get() == "Light",
            colour=self.colour_selector.get() == "Colour",
        )

    def reset_defaults(self) -> None:
        """Restore every control to its default value (does not fire callbacks)."""
        self.width_slider.set(DEFAULTS["width"])
        self.density_slider.set(DEFAULTS["density"])
        self.charset_menu.set(DEFAULTS["charset"])
        self.brightness_slider.set(DEFAULTS["brightness"])
        self.contrast_slider.set(DEFAULTS["contrast"])
        if DEFAULTS["invert"]:
            self.invert_switch.select()
        else:
            self.invert_switch.deselect()
        self.theme_selector.set(DEFAULTS["theme"])
        self.colour_selector.set(DEFAULTS["colour"])
        self._apply_preset(DEFAULTS["preset"])
        self._update_text_row()