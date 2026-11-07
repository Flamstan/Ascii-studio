"""Original-image panel: upload area and image preview."""

import tkinter as tk
from typing import Callable, Optional, Tuple

import customtkinter as ctk
from PIL import Image, ImageTk

from ascii_studio import config
from ascii_studio.core.image_loader import (
    LoadedImage,
    fit_size,
    format_file_size,
)
from ascii_studio.ui import theme
from ascii_studio.ui.panel import Panel
from ascii_studio.ui.widgets import primary_button

RESIZE_DEBOUNCE_MS = 80
STAGE_PADDING = 12
MAX_NAME_LENGTH = 38


def _shorten(name: str, limit: int = MAX_NAME_LENGTH) -> str:
    """Shorten a long filename in the middle, keeping the extension visible."""
    if len(name) <= limit:
        return name
    keep = (limit - 1) // 2
    return f"{name[:keep]}…{name[-keep:]}"


class DropZone(ctk.CTkFrame):
    """Upload area: drag-and-drop target and browse button."""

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

        self._title = ctk.CTkLabel(
            self, text="Drop an image here", font=theme.mono(15, "bold"), text_color=theme.TEXT
        )
        self._title.grid(row=2, column=0)

        formats = " · ".join(ext.strip(".").upper() for ext in config.SUPPORTED_EXTENSIONS)
        ctk.CTkLabel(
            self,
            text=f"or browse your files\n{formats}",
            font=theme.mono(11),
            text_color=theme.TEXT_MUTED,
        ).grid(row=3, column=0, pady=(6, 16))

        primary_button(self, "BROWSE FILES", on_browse, width=160).grid(
            row=4, column=0, pady=(0, 10), sticky="n"
        )

    def set_drop_enabled(self, enabled: bool) -> None:
        self._title.configure(text="Drop an image here" if enabled else "No image loaded")

    def set_highlight(self, on: bool) -> None:
        """Visual feedback while a file is dragged over the window."""
        self.configure(
            border_color=theme.ACCENT if on else theme.ACCENT_DIM,
            fg_color=theme.SURFACE if on else theme.SURFACE_ALT,
        )


class ImagePreview(ctk.CTkFrame):
    """Shows the loaded image, scaled to fit the available space."""

    def __init__(
        self,
        master,
        on_change: Callable[[], None],
        on_clear: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # The stage is the area the image must fit in. The label is *placed*
        # (not gridded) so the image never forces the stage to grow.
        self._stage = ctk.CTkFrame(self, fg_color=theme.SURFACE_ALT, corner_radius=6)
        self._stage.grid(row=0, column=0, sticky="nsew")

        # A plain Tk label + ImageTk gives pixel-exact output on HiDPI screens
        self._image_label = tk.Label(
            self._stage, bg=theme.SURFACE_ALT, bd=0, highlightthickness=0
        )
        self._image_label.place(relx=0.5, rely=0.5, anchor="center")

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        bar.grid_columnconfigure(0, weight=1)

        self._name_label = ctk.CTkLabel(
            bar, text="", font=theme.mono(12), text_color=theme.TEXT, anchor="w"
        )
        self._name_label.grid(row=0, column=0, sticky="ew")

        for column, (text, command) in enumerate(
            (("CHANGE", on_change), ("CLEAR", on_clear)), start=1
        ):
            ctk.CTkButton(
                bar,
                text=text,
                command=command,
                font=theme.mono(11, "bold"),
                fg_color="transparent",
                hover_color=theme.SURFACE,
                text_color=theme.ACCENT,
                border_color=theme.ACCENT_DIM,
                border_width=1,
                corner_radius=4,
                width=80,
                height=28,
            ).grid(row=0, column=column, padx=(6, 0))

        self._source: Optional[Image.Image] = None
        self._photo: Optional[ImageTk.PhotoImage] = None  # keep a reference!
        self._last_box: Optional[Tuple[int, int]] = None
        self._render_job: Optional[str] = None

        self._stage.bind("<Configure>", self._schedule_render)

    def show(self, loaded: LoadedImage) -> None:
        self._source = loaded.image
        self._last_box = None
        self._name_label.configure(text=_shorten(loaded.info.name))
        self._schedule_render()

    def clear(self) -> None:
        self._source = None
        self._photo = None
        self._last_box = None
        self._image_label.configure(image="")

    # ----- rendering ------------------------------------------------------

    def _schedule_render(self, _event=None) -> None:
        """Debounce: window resizing fires many events in quick succession."""
        if self._render_job is not None:
            self.after_cancel(self._render_job)
        self._render_job = self.after(RESIZE_DEBOUNCE_MS, self._render)

    def _render(self) -> None:
        self._render_job = None
        if self._source is None:
            return

        box = (
            self._stage.winfo_width() - 2 * STAGE_PADDING,
            self._stage.winfo_height() - 2 * STAGE_PADDING,
        )
        if box[0] < 10 or box[1] < 10 or box == self._last_box:
            return
        self._last_box = box

        target = fit_size(self._source.size, box)
        resized = (
            self._source
            if target == self._source.size
            else self._source.resize(target, Image.Resampling.LANCZOS)
        )
        self._photo = ImageTk.PhotoImage(resized)
        self._image_label.configure(image=self._photo)

    def destroy(self) -> None:
        if self._render_job is not None:
            try:
                self.after_cancel(self._render_job)
            except Exception:
                pass
        super().destroy()


class OriginalPanel(Panel):
    def __init__(
        self,
        master,
        on_browse: Callable[[], None],
        on_clear: Callable[[], None],
    ) -> None:
        super().__init__(master, "Original")
        self.set_meta("no image")

        self.drop_zone = DropZone(self.body, on_browse)
        self.drop_zone.grid(row=0, column=0, sticky="nsew")

        self.preview = ImagePreview(self.body, on_change=on_browse, on_clear=on_clear)
        self.preview.grid(row=0, column=0, sticky="nsew")
        self.preview.grid_remove()  # hidden until an image is loaded

    def show_image(self, loaded: LoadedImage) -> None:
        info = loaded.info
        self.drop_zone.grid_remove()
        self.preview.grid()
        self.preview.show(loaded)
        w, h = info.original_size
        self.set_meta(f"{w} x {h} · {info.format} · {format_file_size(info.file_size)}")

    def clear(self) -> None:
        self.preview.clear()
        self.preview.grid_remove()
        self.drop_zone.set_highlight(False)
        self.drop_zone.grid()
        self.set_meta("no image")

    def set_drop_enabled(self, enabled: bool) -> None:
        self.drop_zone.set_drop_enabled(enabled)

    def set_drop_highlight(self, on: bool) -> None:
        self.drop_zone.set_highlight(on)