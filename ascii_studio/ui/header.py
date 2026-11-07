"""Top navigation / header bar."""

from typing import Callable

import customtkinter as ctk

from ascii_studio import __version__, config
from ascii_studio.ui import theme

BLINK_INTERVAL_MS = 530


class Header(ctk.CTkFrame):
    def __init__(
        self,
        master,
        on_open: Callable[[], None],
        on_export: Callable[[], None],
        on_about: Callable[[], None],
    ) -> None:
        super().__init__(
            master,
            fg_color=theme.SURFACE_ALT,
            corner_radius=0,
            height=config.HEADER_HEIGHT,
        )
        self.grid_propagate(False)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._cursor_on = True
        self._blink_job = None

        self._build_logo()
        self._build_nav(on_open, on_export, on_about)
        self._blink()

    def _build_logo(self) -> None:
        logo = ctk.CTkFrame(self, fg_color="transparent")
        logo.grid(row=0, column=0, sticky="w", padx=(18, 0))

        ctk.CTkLabel(
            logo, text="$", font=theme.mono(20, "bold"), text_color=theme.ACCENT_DIM
        ).pack(side="left", padx=(0, 8))

        ctk.CTkLabel(
            logo, text="ASCII_STUDIO", font=theme.mono(20, "bold"), text_color=theme.ACCENT
        ).pack(side="left")

        self._cursor = ctk.CTkLabel(
            logo, text="█", font=theme.mono(20, "bold"), text_color=theme.ACCENT
        )
        self._cursor.pack(side="left", padx=(2, 12))

        ctk.CTkLabel(
            logo, text=f"v{__version__}", font=theme.mono(11), text_color=theme.TEXT_MUTED
        ).pack(side="left", pady=(6, 0))

    def _build_nav(self, on_open, on_export, on_about) -> None:
        nav = ctk.CTkFrame(self, fg_color="transparent")
        nav.grid(row=0, column=2, sticky="e", padx=(0, 12))

        for text, command in (
            ("[ Open ]", on_open),
            ("[ Export ]", on_export),
            ("[ About ]", on_about),
        ):
            ctk.CTkButton(
                nav,
                text=text,
                command=command,
                font=theme.mono(13, "bold"),
                fg_color="transparent",
                hover_color=theme.SURFACE,
                text_color=theme.TEXT,
                corner_radius=4,
                width=90,
                height=32,
            ).pack(side="left", padx=2)

    def _blink(self) -> None:
        """Toggle the cursor colour to mimic a blinking terminal cursor."""
        self._cursor_on = not self._cursor_on
        colour = theme.ACCENT if self._cursor_on else theme.SURFACE_ALT
        self._cursor.configure(text_color=colour)
        self._blink_job = self.after(BLINK_INTERVAL_MS, self._blink)

    def destroy(self) -> None:
        if self._blink_job is not None:
            try:
                self.after_cancel(self._blink_job)
            except Exception:
                pass
        super().destroy()