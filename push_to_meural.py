#!/usr/bin/env python3
"""
Main orchestration script — pull images from sources, process them,
upload to Meural, and push to the device.

Usage:
  python3 push_to_meural.py --source met --limit 60
  python3 push_to_meural.py --source artic --limit 60
  python3 push_to_meural.py --source nasa --limit 40
  python3 push_to_meural.py --source all --limit 150 --gallery-name "Proteus: Curated"
  python3 push_to_meural.py --source folder --path /path/to/images
  python3 push_to_meural.py --list-galleries
  python3 push_to_meural.py --list-devices
"""
import argparse
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

from meural_api import MeuralCloud, MeuralLocal
from image_pipeline import process_batch, file_hash, update_meural_item_id


def push_images(processed_paths: list, gallery_name: str, cloud: MeuralCloud, device_id: str):
    """Upload processed images, add to a gallery, push to device."""
    print(f"\n[push] creating/finding gallery: '{gallery_name}'")

    galleries = cloud.get_galleries()
    gallery = next((g for g in galleries if g["name"] == gallery_name), None)
    if gallery:
        gallery_id = gallery["id"]
        print(f"[push] found existing gallery id={gallery_id}")
    else:
        gallery = cloud.create_gallery(gallery_name, orientation="landscape")
        gallery_id = gallery["id"]
        print(f"[push] created gallery id={gallery_id}")

    uploaded = 0
    for img_path in processed_paths:
        try:
            print(f"[push] uploading {img_path.name}...")
            item = cloud.upload_image(img_path, title=img_path.stem)
            item_id = item["id"]
            cloud.add_item_to_gallery(gallery_id, item_id)
            uploaded += 1
            time.sleep(0.5)
        except Exception as e:
            print(f"[push] ERROR uploading {img_path.name}: {e}")

    print(f"\n[push] uploaded {uploaded}/{len(processed_paths)} images")

    if uploaded > 0 and device_id:
        print(f"[push] syncing device {device_id}...")
        try:
            cloud.sync_device(device_id)
            time.sleep(2)
            print(f"[push] loading gallery on device...")
            cloud.load_gallery_on_device(device_id, gallery_id)
            print(f"[push] done! '{gallery_name}' is now active on your Meural.")
        except Exception as e:
            print(f"[push] device sync error: {e}")

    return gallery_id, uploaded


def gather_sources(source: str, limit: int) -> tuple:
    """Returns (source_paths, titles) for the given source."""
    source_paths = []
    titles = []

    if source in ("met", "all"):
        n = limit // 3 if source == "all" else limit
        from sources.met_source import download_images
        items = download_images(limit=n)
        source_paths += [i["path"] for i in items]
        titles += [i["title"] for i in items]

    if source in ("artic", "all"):
        n = limit // 3 if source == "all" else limit
        from sources.artic_source import download_images
        items = download_images(limit=n)
        source_paths += [i["path"] for i in items]
        titles += [i["title"] for i in items]

    if source in ("nasa", "all"):
        n = limit // 3 if source == "all" else limit
        from sources.nasa_source import download_images
        items = download_images(limit=n)
        source_paths += [i["path"] for i in items]
        titles += [i["title"] for i in items]

    if source == "folder":
        return [], []  # handled separately

    return source_paths, titles


def main():
    parser = argparse.ArgumentParser(description="Meural image pipeline")
    parser.add_argument("--source", choices=["met", "artic", "nasa", "all", "folder"],
                        help="Image source(s)")
    parser.add_argument("--limit", type=int, default=150,
                        help="Max total images to fetch and process")
    parser.add_argument("--path", help="Folder path (for --source folder)")
    parser.add_argument("--gallery-name", default="Proteus: Curated",
                        help="Meural gallery name to create/update")
    parser.add_argument("--dry-run", action="store_true",
                        help="Process images but don't upload")
    parser.add_argument("--list-galleries", action="store_true")
    parser.add_argument("--list-devices", action="store_true")
    args = parser.parse_args()

    cloud = MeuralCloud()

    if args.list_galleries:
        cloud.authenticate()
        galleries = cloud.get_galleries()
        print(f"\n{'ID':<10} {'Name':<40} {'Orientation'}")
        print("-" * 60)
        for g in galleries:
            print(f"{g['id']:<10} {g['name']:<40} {g.get('orientation','')}")
        return

    if args.list_devices:
        cloud.authenticate()
        devices = cloud.get_devices()
        for d in devices:
            print(f"id={d['id']} name={d.get('alias', d.get('name','?'))} ip={d.get('localIp','?')}")
        return

    if not args.source:
        parser.print_help()
        return

    cloud.authenticate()

    devices = cloud.get_devices()
    if not devices:
        print("[ERROR] No devices found.")
        sys.exit(1)
    device_id = devices[0]["id"]
    device_name = devices[0].get("alias") or devices[0].get("name", "Unknown")
    print(f"[main] target device: {device_name} (id={device_id})")

    # Gather images
    if args.source == "folder":
        if not args.path:
            print("[ERROR] --path required for folder source")
            sys.exit(1)
        folder = Path(args.path)
        exts = {".jpg", ".jpeg", ".png", ".heic", ".tiff", ".tif"}
        source_paths = [f for f in folder.iterdir() if f.suffix.lower() in exts][:args.limit]
        titles = [p.stem for p in source_paths]
    else:
        source_paths, titles = gather_sources(args.source, args.limit)

    if not source_paths:
        print("[main] no source images found")
        return

    print(f"\n[main] processing {len(source_paths)} images through pipeline...")
    processed = process_batch(source_paths, titles)
    print(f"[main] {len(processed)} images ready after dedup + resize")

    if args.dry_run:
        print("[dry-run] skipping upload — processed files in ~/meural-library/processed/")
        return

    if not processed:
        print("[main] nothing new to upload")
        return

    push_images(processed, args.gallery_name, cloud, device_id)


if __name__ == "__main__":
    main()
