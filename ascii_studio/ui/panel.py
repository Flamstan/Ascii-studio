"""Base panel: a bordered 'terminal window' with a title bar."""

import customtkinter as ctk

from ascii_studio.ui import theme


class Panel(ctk.CTkFrame):
    """Titled container. Subclasses place their content in ``self.body``."""

    def __init__(self, master, title: str) -> None:
        super().__init__(
            master,
            fg_color=theme.SURFACE,
            border_color=theme.BORDER,
            border_width=1,
            corner_radius=6,
        )
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        bar = ctk.CTkFrame(self, fg_color=theme.SURFACE_ALT, corner_radius=0, height=32)
        bar.grid(row=0, column=0, sticky="ew", padx=1, pady=(1, 0))
        bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            bar,
            text=f"> {title.upper()}",
            font=theme.mono(12, "bold"),
            text_color=theme.ACCENT,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=12, pady=5)

        self._meta = ctk.CTkLabel(
            bar, text="", font=theme.mono(11), text_color=theme.TEXT_MUTED, anchor="e"
        )
        self._meta.grid(row=0, column=1, sticky="e", padx=12)

        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=1, column=0, sticky="nsew", padx=8, pady=8)
        self.body.grid_columnconfigure(0, weight=1)
        self.body.grid_rowconfigure(0, weight=1)

    def set_meta(self, text: str) -> None:
        """Small right-aligned info text in the title bar (e.g. image size)."""
        self._meta.configure(text=text)