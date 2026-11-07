"""Settings sidebar. Every control reports changes through ``on_change``."""

from typing import Callable

import customtkinter as ctk

from ascii_studio import config
from ascii_studio.core.charsets import DEFAULT_CHARSET, charset_names
from ascii_studio.core.converter import ConversionSettings
from ascii_studio.ui import theme
from ascii_studio.ui.widgets import (
    LabeledSlider,
    primary_button,
    section_label,
    small_button,
)

DEFAULTS = {
    "width": 100,
    "density": config.DENSITY_MAX,  # full ramp
    "charset": DEFAULT_CHARSET,
    "brightness": 0,
    "contrast": 0,
    "invert": False,
    "theme": "Dark",
    "colour": "Mono",
}


class Sidebar(ctk.CTkFrame):
    def __init__(
        self,
        master,
        on_convert: Callable[[], None],
        on_reset: Callable[[], None],
        on_change: Callable[[], None],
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
        """Single entry point for every control's change callback."""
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
        self.charset_menu = ctk.CTkOptionMenu(
            self._scroll,
            values=charset_names(),
            command=self._changed,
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
        self.theme_selector = self._segmented(["Dark", "Light"], DEFAULTS["theme"])
        self._add(self.theme_selector, pady=(0, 8))
        self.colour_selector = self._segmented(["Mono", "Colour"], DEFAULTS["colour"])
        self._add(self.colour_selector)

    def _segmented(self, values: list, default: str) -> ctk.CTkSegmentedButton:
        seg = ctk.CTkSegmentedButton(
            self._scroll,
            values=values,
            command=self._changed,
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

    # ----- public API -----------------------------------------------------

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
        """Restore every control to its default value (does not fire on_change)."""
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