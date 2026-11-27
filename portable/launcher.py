"""단골병원 홍보팀 사무실 — portable launcher.

Run DanggolOffice.exe and it will:
  1. create a data folder next to the exe (database, access key)
  2. write ~/.claude/claude-office-config.env so the hooks know where to send events
  3. register office-hook.exe in ~/.claude/settings.json (first run / after moving the folder)
  4. start the backend, which also serves the built dashboard
  5. open the dashboard in the default browser

Sub-commands:
  DanggolOffice.exe uninstall   remove the hooks from Claude Code settings
"""

from __future__ import annotations

import json
import os
import secrets
import shutil
import sys
import threading
import time
import webbrowser
from pathlib import Path

HOST = "127.0.0.1"
PORT = 8000
HOOK_EXE_NAME = "office-hook.exe"
HOOK_MARKERS = ("claude-office-hook", "office-hook.exe")
HOOK_TYPES = [
    "SessionStart", "SessionEnd", "PreToolUse", "PostToolUse", "UserPromptSubmit",
    "PermissionRequest", "Notification", "Stop", "SubagentStart", "SubagentStop", "PreCompact",
]
MATCHER_TYPES = {"PreToolUse", "PostToolUse", "PermissionRequest", "Notification", "SubagentStart", "SubagentStop"}


def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def claude_dir() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def snake(name: str) -> str:
    out = ""
    for i, ch in enumerate(name):
        if ch.isupper() and i:
            out += "_"
        out += ch.lower()
    return out


def load_or_create_key(data: Path) -> str:
    key_file = data / "access-key.txt"
    if key_file.exists():
        key = key_file.read_text(encoding="utf-8").strip()
        if key:
            return key
    key = secrets.token_hex(24)
    key_file.write_text(key, encoding="utf-8")
    return key


def write_hook_config(key: str) -> None:
    cfg = claude_dir() / "claude-office-config.env"
    cfg.parent.mkdir(parents=True, exist_ok=True)
    keep: list[str] = []
    if cfg.exists():
        for line in cfg.read_text(encoding="utf-8").splitlines():
            if line.startswith(("CLAUDE_OFFICE_API_KEY=", "CLAUDE_OFFICE_API_URL=")):
                continue
            keep.append(line)
    if not any(l.startswith("CLAUDE_OFFICE_STRIP_PREFIXES=") for l in keep):
        keep.append('CLAUDE_OFFICE_STRIP_PREFIXES="D--,C--Users-"')
    keep.append(f'CLAUDE_OFFICE_API_KEY="{key}"')
    keep.append(f'CLAUDE_OFFICE_API_URL="http://{HOST}:{PORT}/api/v1/events"')
    cfg.write_text("\n".join(keep) + "\n", encoding="utf-8")


def _load_settings(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        print(f"[경고] {path} 를 읽을 수 없어 훅 등록을 건너뜁니다.")
        return {"__invalid__": True}


def _save_settings(path: Path, settings: dict) -> None:
    backup = path.with_name("settings.json.before-danggol-office")
    if path.exists() and not backup.exists():
        shutil.copy2(path, backup)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _strip_ours(hooks: dict) -> bool:
    changed = False
    for hook_type in list(hooks.keys()):
        kept = []
        for entry in hooks[hook_type]:
            try:
                cmd = entry.get("hooks", [])[0].get("command", "")
            except (IndexError, AttributeError):
                cmd = ""
            if any(m in cmd for m in HOOK_MARKERS):
                changed = True
                continue
            kept.append(entry)
        if kept:
            hooks[hook_type] = kept
        else:
            del hooks[hook_type]
    return changed


def register_hooks() -> None:
    hook_exe = app_dir() / HOOK_EXE_NAME
    if not hook_exe.exists():
        print(f"[경고] {hook_exe} 가 없어 훅을 등록하지 못했습니다.")
        return
    path = claude_dir() / "settings.json"
    settings = _load_settings(path)
    if settings.get("__invalid__"):
        return
    hooks = settings.get("hooks", {})
    cmd_base = '"' + hook_exe.as_posix() + '"'
    wanted = {t: f"{cmd_base} {snake(t)}" for t in HOOK_TYPES}
    current = {
        t: [e.get("hooks", [{}])[0].get("command", "") for e in hooks.get(t, [])]
        for t in HOOK_TYPES
    }
    if all(wanted[t] in current[t] for t in HOOK_TYPES) and sum(
        any(m in c for m in HOOK_MARKERS) for cs in current.values() for c in cs
    ) == len(HOOK_TYPES):
        return  # already registered at this location
    _strip_ours(hooks)
    for t in HOOK_TYPES:
        entry: dict = {"hooks": [{"type": "command", "command": wanted[t], "timeout": 2}]}
        if t in MATCHER_TYPES:
            entry["matcher"] = ".*"
        hooks.setdefault(t, []).append(entry)
    settings["hooks"] = hooks
    _save_settings(path, settings)
    print("Claude Code에 훅을 등록했습니다. (새로 여는 Claude Code 작업부터 사무실에 나타납니다)")


def unregister_hooks() -> None:
    path = claude_dir() / "settings.json"
    settings = _load_settings(path)
    if settings.get("__invalid__") or "hooks" not in settings:
        print("등록된 훅이 없습니다.")
        return
    if _strip_ours(settings["hooks"]):
        if not settings["hooks"]:
            del settings["hooks"]
        _save_settings(path, settings)
        print("Claude Code 설정에서 사무실 훅을 뺐습니다.")
    else:
        print("등록된 사무실 훅이 없습니다.")


def open_browser_later(url: str) -> None:
    def _go() -> None:
        import urllib.request

        for _ in range(60):
            try:
                urllib.request.urlopen(f"http://{HOST}:{PORT}/health", timeout=1)
                break
            except Exception:
                time.sleep(0.5)
        webbrowser.open(url)

    threading.Thread(target=_go, daemon=True).start()


def run_server() -> None:
    base = app_dir()
    data = base / "data"
    data.mkdir(exist_ok=True)
    key = load_or_create_key(data)

    os.environ["CLAUDE_OFFICE_API_KEY"] = key
    os.environ["SERVE_STATIC"] = "1"
    os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///" + (data / "visualizer.db").as_posix()
    os.environ.setdefault("LOG_RICH_TRACEBACKS", "0")

    write_hook_config(key)
    register_hooks()

    url = f"http://{HOST}:{PORT}/?token={key}"
    print()
    print("  단골병원 홍보팀 사무실")
    print(f"  화면 주소: {url}")
    print("  이 창을 닫으면 사무실이 꺼집니다.")
    print()
    open_browser_later(url)

    import uvicorn
    from app.main import app

    uvicorn.run(app, host=HOST, port=PORT, log_level="warning")


def main() -> None:
    args = sys.argv[1:]
    if args and args[0] == "uninstall":
        unregister_hooks()
        return
    try:
        run_server()
    except OSError as exc:
        print(f"[오류] 서버를 켜지 못했습니다: {exc}")
        print(f"이미 사무실이 켜져 있거나, {PORT}번 포트를 다른 프로그램이 쓰고 있을 수 있습니다.")
        input("엔터를 누르면 닫힙니다...")


if __name__ == "__main__":
    main()
