"""Main application window."""

import time
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import List, Optional

import customtkinter as ctk

from ascii_studio import __version__, config
from ascii_studio.core.converter import AsciiResult, convert_image
from ascii_studio.core.image_loader import ImageLoadError, LoadedImage, load_image
from ascii_studio.ui import theme
from ascii_studio.ui.ascii_panel import AsciiPanel
from ascii_studio.ui.dnd import DnDMixin, enable_file_drop
from ascii_studio.ui.header import Header
from ascii_studio.ui.image_panel import OriginalPanel
from ascii_studio.ui.sidebar import Sidebar
from ascii_studio.ui.statusbar import StatusBar


class AsciiStudioApp(ctk.CTk, DnDMixin):
    """Root window for ASCII Studio."""

    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode(config.APPEARANCE_MODE)
        ctk.set_default_color_theme(config.COLOR_THEME)

        self.title(f"{config.APP_NAME} v{__version__}")
        self.configure(fg_color=theme.BG)
        self.minsize(config.MIN_WIDTH, config.MIN_HEIGHT)
        self._center_window(config.DEFAULT_WIDTH, config.DEFAULT_HEIGHT)

        # Application state
        self.loaded_image: Optional[LoadedImage] = None
        self.last_result: Optional[AsciiResult] = None
        self._last_dir = str(Path.home())
        self._live_job: Optional[str] = None  # pending debounced re-conversion

        self._build_layout()

        self._dnd_enabled = enable_file_drop(
            self,
            on_drop=self._on_files_dropped,
            on_enter=lambda: self.original_panel.set_drop_highlight(True),
            on_leave=lambda: self.original_panel.set_drop_highlight(False),
        )
        self.original_panel.set_drop_enabled(self._dnd_enabled)

        hint = "Drop an image or click Open" if self._dnd_enabled else "Click Open"
        self.status.set_status(f"Ready. {hint} to get started.")

    # ----- layout ---------------------------------------------------------

    def _center_window(self, width: int, height: int) -> None:
        """Size the window and centre it on the primary screen."""
        x = (self.winfo_screenwidth() - width) // 2
        y = (self.winfo_screenheight() - height) // 2
        self.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")

    def _build_layout(self) -> None:
        # Rows: header | divider | main (stretches) | status bar
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self.header = Header(
            self,
            on_open=self._on_open,
            on_export=self._on_export,
            on_about=self._on_about,
        )
        self.header.grid(row=0, column=0, sticky="ew")

        ctk.CTkFrame(self, height=1, fg_color=theme.BORDER, corner_radius=0).grid(
            row=1, column=0, sticky="ew"
        )

        # Main area: workspace (stretches) | sidebar (fixed width)
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=2, column=0, sticky="nsew", padx=12, pady=12)
        main.grid_columnconfigure(0, weight=1)
        main.grid_columnconfigure(1, weight=0)
        main.grid_rowconfigure(0, weight=1)

        workspace = ctk.CTkFrame(main, fg_color="transparent")
        workspace.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        # "uniform" forces both panels to share the width equally
        workspace.grid_columnconfigure((0, 1), weight=1, uniform="panels")
        workspace.grid_rowconfigure(0, weight=1)

        self.original_panel = OriginalPanel(
            workspace, on_browse=self._on_open, on_clear=self._on_clear_image
        )
        self.original_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.ascii_panel = AsciiPanel(workspace)
        self.ascii_panel.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        self.sidebar = Sidebar(
            main,
            on_convert=self._on_convert,
            on_reset=self._on_reset,
            on_change=self._on_settings_changed,
        )
        self.sidebar.grid(row=0, column=1, sticky="nsew")

        self.status = StatusBar(self)
        self.status.grid(row=3, column=0, sticky="ew")

    # ----- image loading --------------------------------------------------

    def _dialog_patterns(self) -> tuple:
        """File-dialog patterns in both cases (Tk's matching is case-sensitive on Linux)."""
        patterns = []
        for ext in config.SUPPORTED_EXTENSIONS:
            patterns.extend((f"*{ext}", f"*{ext.upper()}"))
        return tuple(patterns)

    def _on_open(self) -> None:
        path = filedialog.askopenfilename(
            title="Open image",
            initialdir=self._last_dir,
            filetypes=[("Image files", self._dialog_patterns())],
        )
        if path:  # empty string / empty tuple means the dialog was cancelled
            self._load_path(path)

    def _on_files_dropped(self, paths: List[str]) -> None:
        if not paths:
            return
        self._load_path(paths[0])
        if len(paths) > 1:
            self.status.set_status(
                f"{len(paths)} files dropped. Only the first was loaded.", "warning"
            )

    def _load_path(self, path: str) -> None:
        name = Path(path).name
        self.status.set_status(f"Loading {name}...")
        self.update_idletasks()  # make the message visible before loading

        try:
            loaded = load_image(path)
        except ImageLoadError as exc:
            self.status.set_status(f"Could not open {name}.", "error")
            messagebox.showerror("Cannot open image", str(exc))
            return

        self._cancel_live_update()
        self.loaded_image = loaded
        self._last_dir = str(loaded.info.path.parent)
        self.original_panel.show_image(loaded)

        w, h = loaded.info.original_size
        scaled = ", scaled" if loaded.info.was_downscaled else ""
        self._run_conversion(prefix=f"Loaded {name} ({w} x {h}{scaled}). ")

    def _on_clear_image(self) -> None:
        self._cancel_live_update()
        self.loaded_image = None
        self.last_result = None
        self.original_panel.clear()
        self.ascii_panel.show_placeholder()
        self.status.set_status("Image cleared.")

    # ----- conversion -----------------------------------------------------

    def _run_conversion(self, prefix: str = "") -> None:
        """Convert the loaded image using the current sidebar settings."""
        if self.loaded_image is None:
            self.status.set_status("Load an image first.", "warning")
            return

        settings = self.sidebar.get_settings()
        self.status.set_status(f"{prefix}Converting...")
        self.update_idletasks()

        start = time.perf_counter()
        try:
            result = convert_image(self.loaded_image.image, settings)
            self.last_result = result
            self.ascii_panel.set_result(result)
        except Exception as exc:  # noqa: BLE001 - show any failure instead of hiding it
            import traceback
            traceback.print_exc()
        elapsed_ms = (time.perf_counter() - start) * 1000

        mode = "colour" if settings.colour else "mono"
        self.status.set_status(
            f"{prefix}{result.columns} x {result.rows} chars · {result.charset} · "
            f"{mode} · {elapsed_ms:.0f} ms"
        )

    def _on_convert(self) -> None:
        self._cancel_live_update()
        self._run_conversion()

    # ----- live updates ---------------------------------------------------

    def _cancel_live_update(self) -> None:
        if self._live_job is not None:
            self.after_cancel(self._live_job)
            self._live_job = None

    def _on_settings_changed(self) -> None:
        """Called by the sidebar whenever a control changes.

        Re-conversion is debounced so dragging a slider doesn't convert on
        every single step.
        """
        if self.loaded_image is None:
            # Nothing to convert, but the preview colours can still follow the theme
            self.ascii_panel.set_theme(self.sidebar.get_settings().light_theme)
            return

        self._cancel_live_update()
        self._live_job = self.after(config.LIVE_UPDATE_DELAY_MS, self._live_update)

    def _live_update(self) -> None:
        self._live_job = None
        self._run_conversion()

    # ----- handlers -------------------------------------------------------

    def _on_reset(self) -> None:
        self._cancel_live_update()
        self.sidebar.reset_defaults()
        if self.loaded_image is None:
            self.ascii_panel.set_theme(False)
            self.status.set_status("Settings reset to defaults.")
        else:
            self._run_conversion(prefix="Settings reset. ")

    # ----- temporary handlers (replaced in later steps) -------------------

    def _on_export(self) -> None:
        self.status.set_status("Export arrives in Step 6.", "warning")

    def _on_about(self) -> None:
        messagebox.showinfo(
            f"About {config.APP_NAME}",
            f"{config.APP_NAME} v{__version__}\n\n"
            "An image-to-ASCII art converter built with\n"
            "Python, CustomTkinter, Pillow and NumPy.",
        )