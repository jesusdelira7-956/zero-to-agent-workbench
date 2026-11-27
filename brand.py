from __future__ import annotations

import base64
import io
import shutil
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:
    Image = None  # type: ignore[assignment]
    ImageDraw = None  # type: ignore[assignment]

APP_NAME = "Zero-to-Agent Workbench"
APP_SLUG = "zero_to_agent_workbench"
REPO_SLUG = "zero-to-agent-workbench"
PUBLISHER = "JesseInTheLab"
APP_VERSION = "2.0.0"
DEFAULT_PORT = 8898
SHORTCUT_NAME = "Zero-to-Agent Workbench.lnk"

PROJECT_DIR = Path(__file__).resolve().parent
WORKSPACE_ROOT = (
    PROJECT_DIR.parents[1]
    if PROJECT_DIR.parent.name == "projects" and len(PROJECT_DIR.parents) >= 2
    else PROJECT_DIR
)
ASSETS_DIR = PROJECT_DIR / "assets"
LOGO_SRC_PATH = ASSETS_DIR / "jesse_lab_logo_src.jpg"
ICO_PATH = ASSETS_DIR / "workbench.ico"
PNG_PATH = ASSETS_DIR / "workbench.png"
BG_JPG_PATH = ASSETS_DIR / "workbench_bg.jpg"

ICO_SIZES: list[tuple[int, int]] = [
    (16, 16),
    (24, 24),
    (32, 32),
    (48, 48),
    (64, 64),
    (128, 128),
    (256, 256),
]


def get_venv_python() -> Path:
    """Resolve local .venv Python, workspace .venv Python, or fallback sys.executable."""
    candidates = [
        PROJECT_DIR / ".venv" / "Scripts" / "python.exe",
        WORKSPACE_ROOT / ".venv" / "Scripts" / "python.exe",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    return Path(sys.executable)


def prepare_circular_logo_from_source(
    source_path: Path,
    png_out: Path = PNG_PATH,
    ico_out: Path = ICO_PATH,
) -> tuple[Path, Path]:
    """Crop the circular emblem from source_path, apply smooth alpha masking, and save 512px PNG + multi-res ICO."""
    if Image is None or ImageDraw is None:
        if PNG_PATH.is_file() and ICO_PATH.is_file():
            return ICO_PATH, PNG_PATH
        raise RuntimeError("Pillow (PIL) is required to generate icons from source images.")
    source = Path(source_path)
    if not source.is_file():
        raise FileNotFoundError(f"Logo source image not found: {source}")

    png_out = Path(png_out)
    ico_out = Path(ico_out)
    png_out.parent.mkdir(parents=True, exist_ok=True)
    ico_out.parent.mkdir(parents=True, exist_ok=True)

    if source.resolve() != LOGO_SRC_PATH.resolve():
        LOGO_SRC_PATH.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, LOGO_SRC_PATH)

    with Image.open(source) as raw_im:
        rgba = raw_im.convert("RGBA")
        w, h = rgba.size
        px = rgba.load()

        # Sample outer corners to locate the circular badge bounds cleanly
        samples = [
            px[4, 4][:3],
            px[max(0, w - 5), 4][:3],
            px[4, max(0, h - 5)][:3],
            px[max(0, w - 5), max(0, h - 5)][:3],
        ]
        bg_r = sum(s[0] for s in samples) / 4.0
        bg_g = sum(s[1] for s in samples) / 4.0
        bg_b = sum(s[2] for s in samples) / 4.0

        min_x, min_y = w, h
        max_x, max_y = -1, -1
        thresh_sq = 26.0 * 26.0
        for y in range(h):
            for x in range(w):
                r, g, b, _a = px[x, y]
                dist_sq = (r - bg_r) ** 2 + (g - bg_g) ** 2 + (b - bg_b) ** 2
                if dist_sq > thresh_sq:
                    if x < min_x:
                        min_x = x
                    if y < min_y:
                        min_y = y
                    if x > max_x:
                        max_x = x
                    if y > max_y:
                        max_y = y

        if max_x <= min_x or max_y <= min_y:
            side = min(w, h)
            left = (w - side) // 2
            top = (h - side) // 2
            cropped = rgba.crop((left, top, left + side, top + side))
        else:
            cx = (min_x + max_x) / 2.0
            cy = (min_y + max_y) / 2.0
            span = max(max_x - min_x, max_y - min_y)
            half = max(16.0, span * 0.505)
            box = (
                max(0, int(round(cx - half))),
                max(0, int(round(cy - half))),
                min(w, int(round(cx + half))),
                min(h, int(round(cy + half))),
            )
            cropped = rgba.crop(box)

        hi_size = 1024
        hi_img = cropped.resize((hi_size, hi_size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (hi_size, hi_size), 0)
        md = ImageDraw.Draw(mask)
        inset = 10
        md.ellipse((inset, inset, hi_size - inset, hi_size - inset), fill=255)

        masked = Image.new("RGBA", (hi_size, hi_size), (0, 0, 0, 0))
        masked.paste(hi_img, (0, 0), mask)

        master_512 = masked.resize((512, 512), Image.Resampling.LANCZOS)
        master_512.save(png_out, format="PNG", optimize=True)

        master_256 = masked.resize((256, 256), Image.Resampling.LANCZOS)
        master_256.save(ico_out, format="ICO", sizes=ICO_SIZES)

    return ico_out, png_out


def install_background_from_source(source_path: Path, bg_out: Path = BG_JPG_PATH) -> Path:
    """Normalize and store the JesseInTheLab widescreen background image."""
    source = Path(source_path)
    if not source.is_file():
        raise FileNotFoundError(f"Background image not found: {source}")
    bg_out = Path(bg_out)
    bg_out.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(source) as im:
        rgb = im.convert("RGB")
        rgb.save(bg_out, format="JPEG", quality=92, optimize=True)
    return bg_out


def generate_workbench_icon(
    ico_path: Path = ICO_PATH,
    png_path: Path = PNG_PATH,
) -> tuple[Path, Path]:
    """Generate 512px PNG & multi-resolution .ico from JesseInTheLab emblem (with zero-dependency asset fallback)."""
    ico_path = Path(ico_path)
    png_path = Path(png_path)
    ico_path.parent.mkdir(parents=True, exist_ok=True)
    png_path.parent.mkdir(parents=True, exist_ok=True)

    # Zero-dependency fast path when pre-built icon assets are already present
    if Image is None or ImageDraw is None:
        if ico_path.is_file() and png_path.is_file():
            return ico_path, png_path
        if ICO_PATH.is_file() and PNG_PATH.is_file():
            if ico_path.resolve() != ICO_PATH.resolve():
                shutil.copy2(ICO_PATH, ico_path)
            if png_path.resolve() != PNG_PATH.resolve():
                shutil.copy2(PNG_PATH, png_path)
            return ico_path, png_path
        raise RuntimeError("Icon assets missing and Pillow (PIL) is not installed.")

    if LOGO_SRC_PATH.is_file():
        return prepare_circular_logo_from_source(LOGO_SRC_PATH, png_out=png_path, ico_out=ico_path)

    if PNG_PATH.is_file():
        with Image.open(PNG_PATH) as im:
            rgba = im.convert("RGBA")
            if png_path.resolve() != PNG_PATH.resolve():
                rgba.resize((512, 512), Image.Resampling.LANCZOS).save(png_path, format="PNG", optimize=True)
            rgba.resize((256, 256), Image.Resampling.LANCZOS).save(ico_path, format="ICO", sizes=ICO_SIZES)
        return ico_path, png_path

    size = 1024
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.ellipse((24, 24, 1000, 1000), fill=(11, 17, 32, 255), outline=(59, 130, 246, 255), width=28)
    draw.ellipse((72, 72, 952, 952), outline=(139, 92, 246, 220), width=14)
    draw.rounded_rectangle((280, 210, 744, 830), radius=64, fill=(19, 28, 52, 255), outline=(96, 165, 250, 255), width=16)
    draw.rounded_rectangle((350, 340, 674, 396), radius=24, fill=(56, 189, 248, 255))
    draw.rounded_rectangle((350, 475, 674, 531), radius=24, fill=(167, 139, 250, 255))
    draw.rounded_rectangle((350, 610, 674, 666), radius=24, fill=(52, 211, 153, 255))

    master_512 = canvas.resize((512, 512), Image.Resampling.LANCZOS)
    master_512.save(png_path, format="PNG", optimize=True)

    master_256 = canvas.resize((256, 256), Image.Resampling.LANCZOS)
    master_256.save(ico_path, format="ICO", sizes=ICO_SIZES)

    return ico_path, png_path


def get_logo_data_uri(size: int = 64) -> str:
    """Return a base64 PNG data URI for embedding the app emblem offline."""
    if not PNG_PATH.is_file():
        generate_workbench_icon()
    try:
        with Image.open(PNG_PATH) as im:
            thumb = im.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            thumb.save(buf, format="PNG", optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    except Exception:
        return ""
