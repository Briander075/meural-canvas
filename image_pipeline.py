"""
Image processing pipeline — resize/crop images to Meural landscape format.
Target: 1920x1080 JPEG, max ~2MB
"""
from pathlib import Path
from PIL import Image, ImageOps
import hashlib
import json
import os

LIBRARY_PATH = Path(os.getenv("MEURAL_LIBRARY_PATH", "/Users/openclaw/meural-library"))
PROCESSED_DIR = LIBRARY_PATH / "processed"
INBOX_DIR = LIBRARY_PATH / "inbox"
REJECTED_DIR = LIBRARY_PATH / "rejected"
INDEX_FILE = LIBRARY_PATH / "index.json"

TARGET_WIDTH = 1920
TARGET_HEIGHT = 1080
MAX_BYTES = 2_000_000  # 2MB upload limit (conservative)
MIN_SOURCE_WIDTH = 800
MIN_SOURCE_HEIGHT = 600


def load_index() -> dict:
    if INDEX_FILE.exists():
        with open(INDEX_FILE) as f:
            return json.load(f)
    return {}


def save_index(index: dict):
    with open(INDEX_FILE, "w") as f:
        json.dump(index, f, indent=2)


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def is_duplicate(path: Path, index: dict) -> bool:
    h = file_hash(path)
    return h in index


def process_image(source_path: Path, title: str = None) -> Path:
    """
    Resize + smart-crop an image to 1920x1080 landscape.
    Returns path to processed file, or None if rejected.
    """
    try:
        img = Image.open(source_path)
        img = ImageOps.exif_transpose(img)  # fix rotation from EXIF
        img = img.convert("RGB")

        w, h = img.size

        # Reject too-small sources
        if w < MIN_SOURCE_WIDTH or h < MIN_SOURCE_HEIGHT:
            print(f"[pipeline] REJECT (too small {w}x{h}): {source_path.name}")
            return None

        # Smart crop: maintain aspect ratio, crop center
        target_ratio = TARGET_WIDTH / TARGET_HEIGHT
        source_ratio = w / h

        if source_ratio > target_ratio:
            # Source is wider — crop sides
            new_w = int(h * target_ratio)
            left = (w - new_w) // 2
            img = img.crop((left, 0, left + new_w, h))
        else:
            # Source is taller — crop top/bottom (keep upper portion for portraits)
            new_h = int(w / target_ratio)
            top = int((h - new_h) * 0.35)  # slight bias toward upper portion
            img = img.crop((0, top, w, top + new_h))

        img = img.resize((TARGET_WIDTH, TARGET_HEIGHT), Image.LANCZOS)

        # Build output path
        stem = title or source_path.stem
        out_name = f"{stem}_{file_hash(source_path)}.jpg"
        out_path = PROCESSED_DIR / out_name

        # Save with quality tuning to stay under size limit
        quality = 88
        while quality >= 60:
            img.save(out_path, "JPEG", quality=quality, optimize=True)
            if out_path.stat().st_size <= MAX_BYTES:
                break
            quality -= 8

        if out_path.stat().st_size > MAX_BYTES:
            print(f"[pipeline] REJECT (still too large at q{quality}): {source_path.name}")
            out_path.unlink(missing_ok=True)
            return None

        print(f"[pipeline] processed: {out_name} ({out_path.stat().st_size // 1024}KB, q{quality})")
        return out_path

    except Exception as e:
        print(f"[pipeline] ERROR processing {source_path.name}: {e}")
        return None


def process_batch(source_paths: list[Path], titles: list[str] = None) -> list:
    """Process a list of source images. Returns list of processed paths."""
    index = load_index()
    processed = []

    for i, src in enumerate(source_paths):
        title = titles[i] if titles and i < len(titles) else None
        h = file_hash(src)

        if is_duplicate(src, index):
            print(f"[pipeline] SKIP (duplicate): {src.name}")
            continue

        out = process_image(src, title)
        if out:
            index[h] = {
                "source": str(src),
                "processed": str(out),
                "title": title or src.stem,
                "meural_item_id": None,  # filled in after upload
            }
            processed.append(out)

    save_index(index)
    return processed


def update_meural_item_id(source_hash: str, item_id):
    index = load_index()
    if source_hash in index:
        index[source_hash]["meural_item_id"] = item_id
        save_index(index)
