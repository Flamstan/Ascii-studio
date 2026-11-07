"""Optional drag-and-drop support via tkinterdnd2.

If tkinterdnd2 is missing or fails to initialise, the app keeps working and
simply doesn't offer drag-and-drop.
"""

from typing import Callable, List, Optional

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD

    DND_AVAILABLE = True
    DnDMixin = TkinterDnD.DnDWrapper
except ImportError:  # pragma: no cover - depends on the environment
    DND_AVAILABLE = False

    class DnDMixin:  # type: ignore[no-redef]
        """Empty stand-in so the app class can always inherit from it."""


def enable_file_drop(
    window,
    on_drop: Callable[[List[str]], None],
    on_enter: Optional[Callable[[], None]] = None,
    on_leave: Optional[Callable[[], None]] = None,
) -> bool:
    """Make ``window`` accept dropped files. Returns True if drag-and-drop is active."""
    if not DND_AVAILABLE:
        return False

    try:
        window.TkdndVersion = TkinterDnD._require(window)
        window.drop_target_register(DND_FILES)
    except Exception:
        return False

    def _enter(event):
        if on_enter:
            on_enter()
        return event.action

    def _leave(event):
        if on_leave:
            on_leave()
        return event.action

    def _drop(event):
        if on_leave:
            on_leave()
        paths = list(window.tk.splitlist(event.data))  # handles {paths with spaces}
        # Defer so the file manager isn't blocked while we load the image
        window.after(10, lambda: on_drop(paths))
        return event.action

    window.dnd_bind("<<DropEnter>>", _enter)
    window.dnd_bind("<<DropLeave>>", _leave)
    window.dnd_bind("<<Drop>>", _drop)
    return True