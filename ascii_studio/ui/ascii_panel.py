"""ASCII preview panel: scrollable, read-only monospace text."""

import customtkinter as ctk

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
        self.set_meta("0 x 0 chars")

        # wrap="none" gives horizontal scrolling, which ASCII art needs.
        # A tiny requested size lets the grid, not the text, decide the layout.
        self.textbox = ctk.CTkTextbox(
            self.body,
            width=10,
            height=10,
            font=theme.mono(11),
            fg_color=theme.SURFACE_ALT,
            text_color=theme.ACCENT,
            border_width=0,
            corner_radius=6,
            wrap="none",
            scrollbar_button_color=theme.BORDER,
            scrollbar_button_hover_color=theme.ACCENT_DIM,
        )
        self.textbox.grid(row=0, column=0, sticky="nsew")

        self.show_placeholder()

    def set_text(self, text: str) -> None:
        self.textbox.configure(state="normal")
        self.textbox.delete("1.0", "end")
        self.textbox.insert("1.0", text)
        self.textbox.configure(state="disabled")

    def show_placeholder(self) -> None:
        self.set_text(PLACEHOLDER)
        self.set_meta("0 x 0 chars")