#!/usr/bin/env python3
"""
Meural slideshow — pushes the next image every run via postcard.
Reads sources_config.json to filter by enabled sources.
Designed to be called by launchd every N minutes.
"""
import json
import random
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

from meural_api import MeuralLocal

LIBRARY = Path(os.path.expanduser('~/meural-library/processed'))
INDEX_FILE = Path(os.path.expanduser('~/meural-library/index.json'))
STATE_FILE = Path(os.path.expanduser('~/meural-library/slideshow_state.json'))
CONFIG_FILE = Path(__file__).parent / 'sources_config.json'

SOURCE_MAP = {
    'met': 'Metropolitan Museum of Art',
    'artic': 'Art Institute of Chicago',
    'nasa': 'NASA APOD',
}

LEGACY_CONFIG_KEYS = {
    'Local Folder',
}


def detect_source(source_path):
    source_path = source_path or ''
    for prefix, name in SOURCE_MAP.items():
        if f'meural_{prefix}_' in source_path:
            return name
    return None

def load_config():
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {}

def load_state():
    if STATE_FILE.exists():
        with open(STATE_FILE) as f:
            return json.load(f)
    return {"queue": [], "index": 0}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

def normalized_enabled_sources(config):
    return {
        key for key, enabled in config.items()
        if enabled and key not in LEGACY_CONFIG_KEYS
    }


def get_enabled_images():
    """Get images from enabled provenance sources only."""
    config = load_config()
    enabled_sources = normalized_enabled_sources(config)

    if not enabled_sources:
        print("[slideshow] no enabled provenance sources in config")
        return []

    index = json.loads(INDEX_FILE.read_text()) if INDEX_FILE.exists() else {}
    enabled_paths = []
    seen = {}

    for hash_id, entry in index.items():
        src = entry.get('source', '')
        processed = entry.get('processed', '')
        src_name = detect_source(src)

        if not src_name or src_name not in enabled_sources:
            continue

        basename = Path(processed).stem if processed else ''
        dedup_key = '_'.join(basename.split('_')[:-1]) if '_' in basename else basename
        if dedup_key in seen:
            continue
        seen[dedup_key] = True

        if processed and Path(processed).exists():
            enabled_paths.append(processed)

    return enabled_paths


def next_image():
    state = load_state()
    enabled = get_enabled_images()

    if not enabled:
        print("[slideshow] no enabled images")
        return None

    enabled_set = set(enabled)
    config = load_config()
    enabled_sources = sorted(normalized_enabled_sources(config))

    rebuild_reason = None
    if not state.get("queue") or state.get("index", 0) >= len(state.get("queue", [])):
        rebuild_reason = "empty or exhausted queue"
    elif set(state.get("queue", [])) != enabled_set:
        rebuild_reason = "enabled image set changed"
    elif state.get("enabled_sources") != enabled_sources:
        rebuild_reason = "source selection changed"

    if rebuild_reason:
        queue = sorted(enabled)
        random.shuffle(queue)
        state["queue"] = queue
        state["index"] = 0
        state["enabled_sources"] = enabled_sources
        save_state(state)
        print(f"[slideshow] new shuffled queue ({len(queue)} images; {rebuild_reason})")

    img_path = Path(state["queue"][state["index"]])
    state["index"] += 1
    save_state(state)

    if not img_path.exists():
        print(f"[slideshow] missing file, skipping: {img_path.name}")
        return next_image()

    return img_path


def main():
    img = next_image()
    if not img:
        return

    print(f"[slideshow] pushing: {img.name}")
    local = MeuralLocal()
    try:
        result = local.postcard(img)
        if result.get("status") == "pass":
            print(f"[slideshow] displayed")
        else:
            print(f"[slideshow] unexpected: {result}")
    except Exception as e:
        print(f"[slideshow] error: {e}")


if __name__ == "__main__":
    main()
