import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    print("[-] Pillow is required: pip install Pillow")
    sys.exit(1)

IMAGE_EXTS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".bmp",
    ".jfif",
    ".avif",
    ".tiff",
    ".jpe",
    ".webp",
}

MAX_SIDE = 1280
WEBP_QUALITY = 80


def _safe_replace(src, dst, retries=5, delay=0.3):
    for attempt in range(retries):
        try:
            src.replace(dst)
            return True
        except PermissionError:
            if attempt == retries - 1:
                print(f"    [-] file busy, skipping: {src.name}")
                return False
            time.sleep(delay)
    return False


def _next_index(target_dir):
    n = 0
    for p in target_dir.iterdir():
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS and p.stem.isdigit():
            n = max(n, int(p.stem))
    return n + 1


def convert_one(path_str):
    src = Path(path_str)
    if not src.exists():
        return
    target_dir = src.parent
    ext = src.suffix.lower()

    if ext not in IMAGE_EXTS:
        print(f"    ~ not an image, skipping: {src.name}")
        return

    idx = _next_index(target_dir)
    dst = target_dir / f"{idx}.webp"

    if ext == ".webp":
        if _safe_replace(src, dst):
            print(f"    = webp -> {dst.name}")
        return

    try:
        with Image.open(src) as img:
            if img.mode in ("P", "CMYK", "LA"):
                img = img.convert("RGBA" if "A" in img.mode else "RGB")
            elif img.mode not in ("RGB", "RGBA", "L"):
                img = img.convert("RGB")
            img.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
            img.save(dst, "WEBP", quality=WEBP_QUALITY, method=6)
        if src.exists():
            src.unlink()
        print(f"    -> {dst.name}")
    except Exception as e:
        print(f"    [-] failed to convert {src.name}: {e}")


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Universal CLI tool to download artbooks from various websites."
    )
    parser.add_argument("url", type=str, help="URL of the gallery or album")
    parser.add_argument("output", type=str, help="Output directory path")
    parser.add_argument(
        "-c",
        "--compressed",
        action="store_true",
        help="Convert non-webp images to WebP (Q80, max 1280px)",
    )
    return parser.parse_args()


def main():
    args = parse_arguments()
    target_dir = Path(args.output)
    target_dir.mkdir(parents=True, exist_ok=True)
    print(f"[*] Target directory: {target_dir}")

    config_data = {
        "extractor": {
            "base-directory": str(target_dir),
            "directory": [],
            "sleep": 0.35, # works fine on most of websites but you can change
        },
        "output": {"mode": "terminal"},
    }

    if args.compressed:
        print(
            f"[*] -c flag active: on-the-fly WebP conversion and numbering (Q{WEBP_QUALITY}, max {MAX_SIDE}px)"
        )
        this_script = str(Path(__file__).resolve())
        config_data["extractor"]["postprocessors"] = [
            {
                "name": "exec",
                "event": "after",
                "async": False,
                "command": [
                    sys.executable,
                    this_script,
                    "--_convert",
                    "{_path}",
                ],
            }
        ]
    else:
        print("[*] Downloading in original quality (no compression)")

    fd, config_path = tempfile.mkstemp(suffix=".json", text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(config_data, f, ensure_ascii=False, indent=4)
        command = [
            sys.executable,
            "-m",
            "gallery_dl",
            "--config",
            config_path,
            args.url,
        ]
        print("[*] Starting download...\n")
        subprocess.run(command, check=True)
        print("\n[+] Done!")
    except FileNotFoundError:
        print("\n[-] gallery-dl not found. Install it via: pip install gallery-dl")
    except subprocess.CalledProcessError:
        print(
            "\n[-] gallery-dl encountered an error (some files may still have been downloaded and numbered)."
        )
    except KeyboardInterrupt:
        print(
            "\n[!] Interrupted — downloaded files have already been numbered sequentially."
        )
    finally:
        if os.path.exists(config_path):
            os.remove(config_path)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--_convert":
        convert_one(sys.argv[2])
    else:
        main()
