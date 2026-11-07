
"""Main application window."""

import time
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import List, Optional

import customtkinter as ctk

from ascii_studio import __version__, config
from ascii_studio.core.converter import AsciiResult, convert_image
from ascii_studio.core.exporter import (
    ExportError,
    render_png,
    save_png,
    save_txt,
)
from ascii_studio.core.image_loader import ImageLoadError, LoadedImage, load_image
from ascii_studio.ui import theme
from ascii_studio.ui.ascii_panel import AsciiPanel
from ascii_studio.ui.dnd import DnDMixin, enable_file_drop
from ascii_studio.ui.export_dialog import ExportDialog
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
        self._last_export_dir: Optional[str] = None
        self._live_job: Optional[str] = None  # pending debounced re-conversion

        self._build_layout()
        self._apply_output_colours()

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
            on_colours_change=self._apply_output_colours,
            on_copy=self._on_copy,
            on_save_txt=self._on_save_txt,
            on_save_png=self._on_save_png,
            on_new_image=self._on_new_image,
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
        if path:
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
        self.update_idletasks()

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

    def _on_new_image(self) -> None:
        """Reset everything to a fresh state, then ask for another image."""
        self._cancel_live_update()
        self.loaded_image = None
        self.last_result = None
        self.original_panel.clear()
        self.sidebar.reset_defaults()
        self._apply_output_colours()
        self.ascii_panel.show_placeholder()
        self.status.set_status("Reset. Choose another image.")
        self._on_open()

    # ----- conversion -----------------------------------------------------

    def _apply_output_colours(self) -> None:
        """Push the sidebar's background/text colours to the preview, instantly."""
        background, text = self.sidebar.get_output_colours()
        self.ascii_panel.set_colours(background, text)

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
            self._apply_output_colours()
            self.ascii_panel.set_result(result)
        except Exception as exc:  # noqa: BLE001 - show any failure instead of hiding it
            traceback.print_exc()
            self.status.set_status("Conversion failed.", "error")
            messagebox.showerror("Conversion failed", str(exc))
            return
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

    def _flush_pending_update(self) -> None:
        """Run a pending debounced conversion now, so exports are never stale."""
        if self._live_job is not None:
            self._cancel_live_update()
            self._run_conversion()

    def _on_settings_changed(self) -> None:
        """Called by the sidebar whenever a control changes.

        Re-conversion is debounced so dragging a slider doesn't convert on
        every single step.
        """
        if self.loaded_image is None:
            self._apply_output_colours()
            return

        self._cancel_live_update()
        self._live_job = self.after(config.LIVE_UPDATE_DELAY_MS, self._live_update)

    def _live_update(self) -> None:
        self._live_job = None
        self._run_conversion()

    def _on_reset(self) -> None:
        self._cancel_live_update()
        self.sidebar.reset_defaults()
        if self.loaded_image is None:
            self._apply_output_colours()
            self.status.set_status("Settings reset to defaults.")
        else:
            self._run_conversion(prefix="Settings reset. ")

    # ----- export ---------------------------------------------------------

    def _require_result(self) -> Optional[AsciiResult]:
        """The current conversion, or None (with a status message) if there isn't one."""
        self._flush_pending_update()
        if self.last_result is None or not self.last_result.text:
            self.status.set_status("Nothing to export yet. Load an image first.", "warning")
            return None
        return self.last_result

    def _export_dir(self) -> str:
        return self._last_export_dir or self._last_dir

    def _default_export_name(self, extension: str) -> str:
        stem = self.loaded_image.info.path.stem if self.loaded_image else "ascii"
        return f"{stem}_ascii{extension}"

    def _on_export(self) -> None:
        """Header [ Export ] button: pop up a small menu at the pointer."""
        menu = tk.Menu(
            self,
            tearoff=0,
            bg=theme.SURFACE,
            fg=theme.TEXT,
            activebackground=theme.ACCENT_DIM,
            activeforeground=theme.BG,
            bd=0,
            font=theme.mono(12),
        )
        menu.add_command(label="Copy to clipboard", command=self._on_copy)
        menu.add_command(label="Save as TXT...", command=self._on_save_txt)
        menu.add_command(label="Save as PNG...", command=self._on_save_png)
        try:
            menu.tk_popup(self.winfo_pointerx(), self.winfo_pointery())
        finally:
            menu.grab_release()

    def _on_copy(self) -> None:
        result = self._require_result()
        if result is None:
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(result.text)
            self.update()
        except tk.TclError as exc:
            self.status.set_status("Could not copy to the clipboard.", "error")
            messagebox.showerror("Copy failed", str(exc))
            return
        self.status.set_status(
            f"Copied {result.columns} x {result.rows} chars ({len(result.text):,} characters) "
            "to the clipboard."
        )

    def _on_save_txt(self) -> None:
        result = self._require_result()
        if result is None:
            return
        path = filedialog.asksaveasfilename(
            title="Save ASCII as text",
            defaultextension=".txt",
            filetypes=[("Text file", "*.txt")],
            initialdir=self._export_dir(),
            initialfile=self._default_export_name(".txt"),
        )
        if not path:
            return
        try:
            save_txt(result.text, path)
        except ExportError as exc:
            self.status.set_status("Could not save the text file.", "error")
            messagebox.showerror("Export failed", str(exc))
            return
        self._last_export_dir = str(Path(path).parent)
        self.status.set_status(f"Saved {Path(path).name}")

    def _on_save_png(self) -> None:
        result = self._require_result()
        if result is None:
            return

        background, text = self.sidebar.get_output_colours()
        dialog = ExportDialog(self, result, background, text)
        self.wait_window(dialog)
        options = dialog.options
        if options is None:
            self.status.set_status("PNG export cancelled.")
            return

        path = filedialog.asksaveasfilename(
            title="Save ASCII as PNG",
            defaultextension=".png",
            filetypes=[("PNG image", "*.png")],
            initialdir=self._export_dir(),
            initialfile=self._default_export_name(".png"),
        )
        if not path:
            self.status.set_status("PNG export cancelled.")
            return

        self.status.set_status("Rendering PNG...")
        self.update_idletasks()
        try:
            image = render_png(result, options)
            save_png(image, path)
        except ExportError as exc:
            self.status.set_status("PNG export failed.", "error")
            messagebox.showerror("Export failed", str(exc))
            return
        except Exception as exc:  # noqa: BLE001
            traceback.print_exc()
            self.status.set_status("PNG export failed.", "error")
            messagebox.showerror("Export failed", str(exc))
            return

        self._last_export_dir = str(Path(path).parent)
        self.status.set_status(f"Saved {Path(path).name} ({image.width} x {image.height} px)")

    # ----- about ----------------------------------------------------------

    def _on_about(self) -> None:
        messagebox.showinfo(
            f"About {config.APP_NAME}",
            f"{config.APP_NAME} v{__version__}\n\n"
            "An image-to-ASCII art converter built with\n"
            "Python, CustomTkinter, Pillow and NumPy.",
        )
