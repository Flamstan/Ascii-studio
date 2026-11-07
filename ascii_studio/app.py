"""Main application window."""

from tkinter import messagebox

import customtkinter as ctk

from ascii_studio import __version__, config
from ascii_studio.ui import theme
from ascii_studio.ui.ascii_panel import AsciiPanel
from ascii_studio.ui.header import Header
from ascii_studio.ui.image_panel import OriginalPanel
from ascii_studio.ui.sidebar import Sidebar
from ascii_studio.ui.statusbar import StatusBar


class AsciiStudioApp(ctk.CTk):
    """Root window for ASCII Studio."""

    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode(config.APPEARANCE_MODE)
        ctk.set_default_color_theme(config.COLOR_THEME)

        self.title(f"{config.APP_NAME} v{__version__}")
        self.configure(fg_color=theme.BG)
        self.minsize(config.MIN_WIDTH, config.MIN_HEIGHT)
        self._center_window(config.DEFAULT_WIDTH, config.DEFAULT_HEIGHT)

        self._build_layout()
        self.status.set_status("Ready. Load an image to get started.")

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

        self.original_panel = OriginalPanel(workspace, on_browse=self._on_open)
        self.original_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.ascii_panel = AsciiPanel(workspace)
        self.ascii_panel.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        self.sidebar = Sidebar(main, on_convert=self._on_convert, on_reset=self._on_reset)
        self.sidebar.grid(row=0, column=1, sticky="nsew")

        self.status = StatusBar(self)
        self.status.grid(row=3, column=0, sticky="ew")

    # ----- temporary handlers (replaced in later steps) -------------------

    def _on_open(self) -> None:
        self.status.set_status("Image upload arrives in Step 3.", "warning")

    def _on_export(self) -> None:
        self.status.set_status("Export arrives in Step 6.", "warning")

    def _on_convert(self) -> None:
        self.status.set_status("Conversion arrives in Step 4.", "warning")

    def _on_reset(self) -> None:
        self.sidebar.reset_defaults()
        self.status.set_status("Settings reset to defaults.")

    def _on_about(self) -> None:
        messagebox.showinfo(
            f"About {config.APP_NAME}",
            f"{config.APP_NAME} v{__version__}\n\n"
            "An image-to-ASCII art converter built with\n"
            "Python, CustomTkinter, Pillow and NumPy.",
        )