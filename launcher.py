from __future__ import annotations

import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any, Dict, Optional

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import brand  # noqa: E402
import model_gateway  # noqa: E402
import web_server  # noqa: E402


def _configure_utf8_console() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def set_console_title(title: str) -> None:
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.kernel32.SetConsoleTitleW(str(title))
    except Exception:
        pass


def is_http_alive(url: str, timeout: float = 1.5) -> bool:
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", None) or resp.getcode()
            return 200 <= int(status or 200) < 400
    except Exception:
        return False


def find_ollama_executable() -> Optional[Path]:
    on_path = shutil.which("ollama")
    if on_path:
        p = Path(on_path)
        if p.is_file():
            return p
    local_app = Path(os.environ.get("LOCALAPPDATA", ""))
    candidates = [
        local_app / "Programs" / "Ollama" / "ollama.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Ollama" / "ollama.exe",
    ]
    for cand in candidates:
        if str(cand) and cand.is_file():
            return cand
    return None


def ensure_ollama_running(
    ollama_url: str = model_gateway.DEFAULT_OLLAMA_URL,
    wait_seconds: float = 6.0,
) -> Dict[str, Any]:
    probe = model_gateway.probe_ollama(ollama_url=ollama_url, timeout=1.5)
    if probe["online"]:
        return {**probe, "started_by_launcher": False}

    ollama_exe = find_ollama_executable()
    if ollama_exe is None:
        return {
            **probe,
            "started_by_launcher": False,
            "note": "ollama.exe not found; Built-in Offline Simulator & Cloud models remain ready.",
        }

    creation_flags = 0
    if sys.platform == "win32":
        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(
            subprocess, "DETACHED_PROCESS", 0
        )

    try:
        subprocess.Popen(
            [str(ollama_exe), "serve"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creation_flags,
        )
    except Exception as exc:
        return {**probe, "started_by_launcher": False, "note": f"Could not start Ollama: {exc}"}

    deadline = time.monotonic() + max(0.5, float(wait_seconds))
    while time.monotonic() < deadline:
        probe = model_gateway.probe_ollama(ollama_url=ollama_url, timeout=1.2)
        if probe["online"]:
            return {**probe, "started_by_launcher": True}
        time.sleep(0.5)

    return {
        **probe,
        "started_by_launcher": True,
        "note": "Ollama started in background; Built-in Offline Simulator is ready immediately.",
    }


def main(argv: Optional[list[str]] = None) -> int:
    _configure_utf8_console()

    parser = argparse.ArgumentParser(description=f"Launch {brand.APP_NAME} Web UI")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=brand.DEFAULT_PORT, help=f"Port (default {brand.DEFAULT_PORT})")
    parser.add_argument("--ollama-url", default=model_gateway.DEFAULT_OLLAMA_URL, help="Local Ollama URL")
    parser.add_argument("--no-browser", action="store_true", help="Do not open browser automatically")
    parser.add_argument("--check-only", action="store_true", help="Verify environment & icon assets then exit")
    args = parser.parse_args(argv)

    set_console_title(f"{brand.APP_NAME} v{brand.APP_VERSION} — {brand.PUBLISHER} (Port {args.port})")

    ico_path, png_path = brand.generate_workbench_icon()
    ollama_status = ensure_ollama_running(ollama_url=args.ollama_url)

    print(f"=== {brand.APP_NAME} v{brand.APP_VERSION} ({brand.PUBLISHER}) Bootstrapper ===")
    print(f"[Check] Icon Assets : {ico_path} / {png_path}")
    if ollama_status.get("online"):
        print(f"[Check] Ollama      : Online ({len(ollama_status.get('models', []))} models)")
    else:
        print("[Check] Ollama      : Offline (Built-in Offline Simulator active)")

    if args.check_only:
        print(json.dumps({"icon": str(ico_path), "png": str(png_path), "ollama": ollama_status}, indent=2))
        return 0

    url = f"http://{args.host}:{args.port}"
    if is_http_alive(f"{url}/api/health", timeout=1.5):
        print(f"[Launcher] {brand.APP_NAME} is already running at {url}")
        if not args.no_browser:
            webbrowser.open(url)
            time.sleep(1.0)
        return 0

    print(f"[Launcher] Starting Web UI on {url}")
    print("Keep this window open (or minimize it) while using the Web UI. Press Ctrl+C to stop.")
    web_server.run_server(
        host=args.host,
        port=args.port,
        ollama_url=args.ollama_url,
        open_browser=not args.no_browser,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
