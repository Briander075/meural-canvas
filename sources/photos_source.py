"""
Apple Photos source — export images from your Photos library via osxphotos.
"""
import sys
import subprocess
from pathlib import Path
import tempfile


def get_photos(limit: int = 100, album: str = None, keyword: str = None) -> list[dict]:
    """
    Query Apple Photos library and export originals to a temp dir.
    Returns list of dicts: {path, title, date, album}.
    """
    # Build osxphotos query
    cmd = [
        sys.executable, "-m", "osxphotos", "export",
        "--skip-live-photos",
        "--skip-bursts",
        "--skip-screenshots",
        "--jpeg",                # convert to JPEG
        "--jpeg-quality", "0.9",
        "--no-progress",
    ]

    if album:
        cmd += ["--album", album]
    if keyword:
        cmd += ["--keyword", keyword]

    # Export to temp dir
    tmpdir = Path(tempfile.mkdtemp(prefix="meural_photos_"))
    cmd.append(str(tmpdir))

    print(f"[photos] exporting from Photos library (limit={limit}, album={album})...")
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            print(f"[photos] osxphotos error: {result.stderr}")
            return []
    except subprocess.TimeoutExpired:
        print("[photos] export timed out")
        return []

    # Collect exported files
    files = sorted(tmpdir.rglob("*.jpg"), key=lambda p: p.stat().st_mtime, reverse=True)
    if limit:
        files = files[:limit]

    results = []
    for f in files:
        results.append({
            "path": f,
            "title": f.stem,
            "album": album or "Apple Photos",
        })

    print(f"[photos] exported {len(results)} photos to {tmpdir}")
    return results


def list_albums() -> list[str]:
    """List all album names in your Photos library."""
    result = subprocess.run(
        [sys.executable, "-m", "osxphotos", "albums", "--json"],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode != 0:
        return []
    import json
    try:
        data = json.loads(result.stdout)
        return [a["title"] for a in data]
    except Exception:
        return []
