"""Original-image panel with the upload area."""

from typing import Callable

import customtkinter as ctk

from ascii_studio import config
from ascii_studio.ui import theme
from ascii_studio.ui.panel import Panel
from ascii_studio.ui.widgets import primary_button


class DropZone(ctk.CTkFrame):
    """Upload area. Click-to-browse now; drag-and-drop is added in Step 3."""

    def __init__(self, master, on_browse: Callable[[], None]) -> None:
        super().__init__(
            master,
            fg_color=theme.SURFACE_ALT,
            border_color=theme.ACCENT_DIM,
            border_width=2,
            corner_radius=8,
        )
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure((0, 4), weight=1)

        ctk.CTkLabel(
            self, text="[ + ]", font=theme.mono(40, "bold"), text_color=theme.ACCENT
        ).grid(row=1, column=0, pady=(0, 10))

        ctk.CTkLabel(
            self, text="Drop an image here", font=theme.mono(15, "bold"), text_color=theme.TEXT
        ).grid(row=2, column=0)

        formats = " · ".join(ext.strip(".").upper() for ext in config.SUPPORTED_EXTENSIONS)
        ctk.CTkLabel(
            self, text=f"or browse your files\n{formats}",
            font=theme.mono(11), text_color=theme.TEXT_MUTED,
        ).grid(row=3, column=0, pady=(6, 16))

        primary_button(self, "BROWSE FILES", on_browse, width=160).grid(
            row=4, column=0, pady=(0, 10), sticky="n"
        )


class OriginalPanel(Panel):
    def __init__(self, master, on_browse: Callable[[], None]) -> None:
        super().__init__(master, "Original")
        self.set_meta("no image")

        self.drop_zone = DropZone(self.body, on_browse)
        self.drop_zone.grid(row=0, column=0, sticky="nsew")