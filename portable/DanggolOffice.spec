# PyInstaller spec — builds dist/DanggolOffice/ with two executables:
#   DanggolOffice.exe  (console: runs the office server + dashboard)
#   office-hook.exe    (no console: called by Claude Code hooks)
# Build:  cd portable && ..\backend\.venv\Scripts\pyinstaller DanggolOffice.spec --noconfirm
# Needs:  frontend built first (cd frontend && npm run build) -> frontend/out

from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).parent
BACKEND = ROOT / "backend"
HOOKS_SRC = ROOT / "hooks" / "src"
FRONT_OUT = ROOT / "frontend" / "out"

server_hidden = (
    collect_submodules("app")
    + collect_submodules("uvicorn")
    + collect_submodules("aiosqlite")
    + collect_submodules("sqlalchemy.dialects.sqlite")
)

server = Analysis(
    [str(Path(SPECPATH) / "launcher.py")],
    pathex=[str(BACKEND)],
    datas=[(str(FRONT_OUT), "static")],
    hiddenimports=server_hidden,
    excludes=["tkinter", "pytest"],
)
hook = Analysis(
    [str(Path(SPECPATH) / "hook_entry.py")],
    pathex=[str(HOOKS_SRC)],
    hiddenimports=collect_submodules("claude_office_hooks"),
    excludes=["tkinter", "pytest"],
)

server_pyz = PYZ(server.pure)
hook_pyz = PYZ(hook.pure)

server_exe = EXE(
    server_pyz, server.scripts, [], exclude_binaries=True,
    name="DanggolOffice", console=True, upx=False,
)
hook_exe = EXE(
    hook_pyz, hook.scripts, [], exclude_binaries=True,
    name="office-hook", console=False, upx=False,
)

coll = COLLECT(
    server_exe, server.binaries, server.datas,
    hook_exe, hook.binaries, hook.datas,
    upx=False, name="DanggolOffice",
)
