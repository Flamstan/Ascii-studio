"""Entry point for ASCII Studio."""

from ascii_studio.app import AsciiStudioApp


def main() -> None:
    app = AsciiStudioApp()
    app.mainloop()


if __name__ == "__main__":
    main()