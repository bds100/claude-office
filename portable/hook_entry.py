"""office-hook.exe — windowless hook bridge called by Claude Code.

Built without a console so no window flashes on every tool call. A windowed
PyInstaller build starts with sys.stdin = None, so re-attach the inherited
stdin pipe (fd 0) before handing off to the original hook handler.
"""

import io
import os
import sys


def _reattach_stdin() -> None:
    # Always rebuild stdin as UTF-8: Claude Code sends UTF-8 JSON, but a frozen
    # Windows exe may default the pipe to the locale codec (cp949), which
    # garbles non-ASCII paths such as "D:\AI프로젝트".
    try:
        stream = io.TextIOWrapper(os.fdopen(0, "rb", closefd=False), encoding="utf-8", errors="replace")
        sys.stdin = sys.__stdin__ = stream
    except OSError:
        pass
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))
            setattr(sys, f"__{name}__", getattr(sys, name))


if __name__ == "__main__":
    _reattach_stdin()
    from claude_office_hooks.main import main

    main()
