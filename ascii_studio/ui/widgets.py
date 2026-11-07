"""Small reusable widgets shared by the UI panels."""

from typing import Callable, Optional

import customtkinter as ctk

from ascii_studio.ui import theme


def section_label(master, text: str) -> ctk.CTkLabel:
    """A '// SECTION' heading used in the sidebar."""
    return ctk.CTkLabel(
        master,
        text=f"// {text.upper()}",
        font=theme.mono(11, "bold"),
        text_color=theme.ACCENT_DIM,
        anchor="w",
    )


def primary_button(master, text: str, command: Optional[Callable] = None, **kw) -> ctk.CTkButton:
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        font=theme.mono(13, "bold"),
        fg_color=theme.ACCENT,
        hover_color=theme.ACCENT_HOVER,
        text_color=theme.BG,
        corner_radius=4,
        height=36,
        **kw,
    )


def secondary_button(master, text: str, command: Optional[Callable] = None, **kw) -> ctk.CTkButton:
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        font=theme.mono(13, "bold"),
        fg_color="transparent",
        hover_color=theme.SURFACE,
        text_color=theme.ACCENT,
        border_color=theme.ACCENT_DIM,
        border_width=1,
        corner_radius=4,
        height=36,
        **kw,
    )

def small_button(master, text: str, command: Optional[Callable] = None, **kw) -> ctk.CTkButton:
    """Compact outlined button for dense button rows."""
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        font=theme.mono(11, "bold"),
        fg_color="transparent",
        hover_color=theme.SURFACE,
        text_color=theme.ACCENT,
        border_color=theme.ACCENT_DIM,
        border_width=1,
        corner_radius=4,
        height=30,
        **kw,
    )

class LabeledSlider(ctk.CTkFrame):
    """A slider with a caption on the left and the live value on the right."""

    def __init__(
        self,
        master,
        label: str,
        from_: float,
        to: float,
        value: float,
        steps: Optional[int] = None,
        fmt: str = "{:.0f}",
        command: Optional[Callable[[float], None]] = None,
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._fmt = fmt
        self._command = command

        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text=label, font=theme.mono(12), text_color=theme.TEXT, anchor="w"
        ).grid(row=0, column=0, sticky="w")

        self._value_label = ctk.CTkLabel(
            self, text="", font=theme.mono(12, "bold"), text_color=theme.ACCENT, anchor="e"
        )
        self._value_label.grid(row=0, column=1, sticky="e")

        self.slider = ctk.CTkSlider(
            self,
            from_=from_,
            to=to,
            number_of_steps=steps,
            command=self._on_change,
            fg_color=theme.BORDER,
            progress_color=theme.ACCENT_DIM,
            button_color=theme.ACCENT,
            button_hover_color=theme.ACCENT_HOVER,
        )
        self.slider.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))

        self.set(value)

    def _on_change(self, value: float) -> None:
        self._update_label(value)
        if self._command:
            self._command(value)

    def _update_label(self, value: float) -> None:
        self._value_label.configure(text=self._fmt.format(value))

    def get(self) -> float:
        return self.slider.get()

    def set(self, value: float) -> None:
        self.slider.set(value)
        self._update_label(value)