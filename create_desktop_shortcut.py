from __future__ import annotations

import argparse
import ctypes
import json
import subprocess
import sys
from pathlib import Path
from typing import Optional

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import brand  # noqa: E402

LEGACY_SHORTCUT_NAMES = ("Zero-to-Agent Rosetta Stone.lnk",)


def _ps_quote(value: str) -> str:
    return value.replace("'", "''")


def get_windows_desktop_dir() -> Path:
    """Resolve the active Windows Desktop folder reliably."""
    if sys.platform == "win32":
        try:
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"],
                check=True,
                capture_output=True,
                text=True,
            )
            raw = proc.stdout.strip()
            if raw:
                return Path(raw)
        except Exception:
            pass
    return Path.home() / "Desktop"


def create_windows_shortcut(
    shortcut_path: Path,
    target_path: Path,
    arguments: str,
    working_dir: Path,
    icon_path: Path,
    description: str,
    window_style: int = 1,
) -> Path:
    """Create a Windows .lnk Desktop shortcut via WScript.Shell COM."""
    shortcut_path = Path(shortcut_path)
    shortcut_path.parent.mkdir(parents=True, exist_ok=True)
    icon_location = f"{Path(icon_path)},0"

    ps_script = "\n".join(
        [
            "$ErrorActionPreference = 'Stop'",
            "$ws = New-Object -ComObject WScript.Shell",
            f"$sc = $ws.CreateShortcut('{_ps_quote(str(shortcut_path))}')",
            f"$sc.TargetPath = '{_ps_quote(str(target_path))}'",
            f"$sc.Arguments = '{_ps_quote(arguments)}'",
            f"$sc.WorkingDirectory = '{_ps_quote(str(working_dir))}'",
            f"$sc.IconLocation = '{_ps_quote(icon_location)}'",
            f"$sc.Description = '{_ps_quote(description)}'",
            f"$sc.WindowStyle = {int(window_style)}",
            "$sc.Save()",
        ]
    )
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        check=True,
        capture_output=True,
        text=True,
    )

    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SHChangeNotify(0x08000000, 0x0000, None, None)
        except Exception:
            pass
    return shortcut_path


def install_desktop_shortcut(
    desktop_dir: Optional[Path] = None,
    port: int = brand.DEFAULT_PORT,
    shortcut_name: str = brand.SHORTCUT_NAME,
) -> dict[str, str]:
    """Generate Workbench .ico/.png, remove legacy shortcut if present, and install Desktop .lnk."""
    ico_path, png_path = brand.generate_workbench_icon()
    target_dir = Path(desktop_dir) if desktop_dir is not None else get_windows_desktop_dir()

    for old_name in LEGACY_SHORTCUT_NAMES:
        old_path = target_dir / old_name
        if old_path.is_file():
            try:
                old_path.unlink()
            except Exception:
                pass

    shortcut_path = target_dir / shortcut_name
    python_exe = brand.get_venv_python()
    launcher_path = PROJECT_DIR / "launcher.py"
    arguments = f'"{launcher_path}" --port {int(port)}'

    create_windows_shortcut(
        shortcut_path=shortcut_path,
        target_path=python_exe,
        arguments=arguments,
        working_dir=brand.WORKSPACE_ROOT,
        icon_path=ico_path,
        description=f"Launch {brand.APP_NAME} ({brand.PUBLISHER}) Web UI & Model Testing Lab",
        window_style=1,
    )
    return {
        "shortcut": str(shortcut_path),
        "target": str(python_exe),
        "arguments": arguments,
        "working_dir": str(brand.WORKSPACE_ROOT),
        "icon": str(ico_path),
        "icon_png": str(png_path),
    }


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=f"Create {brand.APP_NAME} Desktop shortcut and icon.")
    parser.add_argument("--desktop-dir", default=None, help="Override target Desktop directory")
    parser.add_argument("--port", type=int, default=brand.DEFAULT_PORT, help=f"Port number (default {brand.DEFAULT_PORT})")
    parser.add_argument("--name", default=brand.SHORTCUT_NAME, help="Shortcut filename (.lnk)")
    args = parser.parse_args(argv)

    result = install_desktop_shortcut(
        desktop_dir=Path(args.desktop_dir) if args.desktop_dir else None,
        port=args.port,
        shortcut_name=args.name,
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
