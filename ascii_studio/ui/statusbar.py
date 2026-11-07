"""Bottom status bar for user feedback."""

import customtkinter as ctk

from ascii_studio import config
from ascii_studio.ui import theme

_LEVEL_COLOURS = {
    "info": theme.ACCENT,
    "warning": theme.WARNING,
    "error": theme.ERROR,
}


class StatusBar(ctk.CTkFrame):
    def __init__(self, master) -> None:
        super().__init__(
            master,
            fg_color=theme.SURFACE_ALT,
            corner_radius=0,
            height=config.STATUSBAR_HEIGHT,
        )
        self.grid_propagate(False)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._dot = ctk.CTkLabel(self, text="●", font=theme.mono(10), text_color=theme.ACCENT)
        self._dot.grid(row=0, column=0, padx=(14, 6))

        self._message = ctk.CTkLabel(
            self, text="", font=theme.mono(11), text_color=theme.TEXT, anchor="w"
        )
        self._message.grid(row=0, column=1, sticky="w")

        formats = " · ".join(ext.strip(".").upper() for ext in config.SUPPORTED_EXTENSIONS)
        ctk.CTkLabel(
            self, text=formats, font=theme.mono(11), text_color=theme.TEXT_MUTED
        ).grid(row=0, column=2, padx=14)

    def set_status(self, message: str, level: str = "info") -> None:
        self._dot.configure(text_color=_LEVEL_COLOURS.get(level, theme.ACCENT))
        self._message.configure(text=message)