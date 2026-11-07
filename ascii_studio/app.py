"""Main application window."""

import customtkinter as ctk

from ascii_studio import __version__, config


class AsciiStudioApp(ctk.CTk):
    """Root window for ASCII Studio."""

    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode(config.APPEARANCE_MODE)
        ctk.set_default_color_theme(config.COLOR_THEME)

        self.title(f"{config.APP_NAME} v{__version__}")
        self.minsize(config.MIN_WIDTH, config.MIN_HEIGHT)
        self._center_window(config.DEFAULT_WIDTH, config.DEFAULT_HEIGHT)

        self._build_placeholder()

    def _center_window(self, width: int, height: int) -> None:
        """Size the window and centre it on the primary screen."""
        x = (self.winfo_screenwidth() - width) // 2
        y = (self.winfo_screenheight() - height) // 2
        self.geometry(f"{width}x{height}+{x}+{max(y, 0)}")

    def _build_placeholder(self) -> None:
        """Temporary content, replaced by the real layout in Step 2."""
        label = ctk.CTkLabel(
            self,
            text=f"{config.APP_NAME}\nProject setup complete.",
            font=ctk.CTkFont(family="Courier New", size=24, weight="bold"),
        )
        label.pack(expand=True)