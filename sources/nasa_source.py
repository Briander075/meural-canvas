"""
NASA Astronomy Picture of the Day source.
Free API key (DEMO_KEY works for light use; 30 req/hour, 50/day).
"""
import requests
import time
from pathlib import Path
import tempfile

APOD_URL = "https://api.nasa.gov/planetary/apod"
API_KEY = "DEMO_KEY"  # replace with real key from https://api.nasa.gov if needed


def download_images(limit: int = 40) -> list[dict]:
    """
    Fetch random APOD images (images only, not videos).
    Returns list of {path, title, source}.
    """
    tmpdir = Path(tempfile.mkdtemp(prefix="meural_nasa_"))
    results = []
    attempts = 0
    max_attempts = limit * 3  # overfetch since some are videos

    while len(results) < limit and attempts < max_attempts:
        batch = min(limit * 2, 100)  # fetch in batches
        try:
            resp = requests.get(
                APOD_URL,
                params={"api_key": API_KEY, "count": batch},
                timeout=15,
            )
            resp.raise_for_status()
            items = resp.json()
        except Exception as e:
            print(f"[nasa] API error: {e}")
            break

        for item in items:
            if len(results) >= limit:
                break
            if item.get("media_type") != "image":
                continue  # skip videos

            img_url = item.get("hdurl") or item.get("url")
            if not img_url:
                continue

            title = item.get("title", "NASA_APOD")
            date = item.get("date", "")
            safe_name = "".join(c for c in f"NASA_{date}_{title}" if c.isalnum() or c in " _-")[:60]

            try:
                print(f"[nasa] downloading: {title}")
                img_resp = requests.get(img_url, timeout=30, stream=True)
                img_resp.raise_for_status()

                # Only accept images (some URLs redirect to video)
                content_type = img_resp.headers.get("content-type", "")
                if "image" not in content_type:
                    continue

                out_path = tmpdir / f"{safe_name}.jpg"
                with open(out_path, "wb") as f:
                    for chunk in img_resp.iter_content(65536):
                        f.write(chunk)

                results.append({
                    "path": out_path,
                    "title": title,
                    "source": "NASA APOD",
                })
                time.sleep(0.2)

            except Exception as e:
                print(f"[nasa] skipping '{title}': {e}")

        attempts += batch
        if len(results) < limit:
            time.sleep(1)

    print(f"[nasa] downloaded {len(results)} images")
    return results
