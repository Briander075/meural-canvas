"""
Metropolitan Museum of Art source — public domain artworks via open API.
No API key required.
"""
import requests
import time
from pathlib import Path
import tempfile

BASE = "https://collectionapi.metmuseum.org/public/collection/v1"
IIIF_BASE = "https://images.metmuseum.org/CRDImages"

# Departments that tend to have great landscape/painting images
GOOD_DEPARTMENTS = [
    11,  # European Paintings
    21,  # Modern Art
    1,   # American Decorative Arts
    10,  # Drawings and Prints (selective)
    13,  # Greek and Roman Art (selective)
]


def search_artworks(query: str = "", department_id: int = None, limit: int = 50) -> list[int]:
    """Search for public domain artworks with images. Returns object IDs."""
    params = {
        "hasImages": "true",
        "isPublicDomain": "true",
    }
    if query:
        params["q"] = query
    if department_id:
        params["departmentId"] = department_id

    resp = requests.get(f"{BASE}/search", params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    ids = data.get("objectIDs") or []
    return ids[:limit]


def get_object(object_id: int) -> dict:
    resp = requests.get(f"{BASE}/objects/{object_id}", timeout=10)
    resp.raise_for_status()
    return resp.json()


def download_images(limit: int = 60, queries: list = None) -> list[dict]:
    """
    Fetch and download Met artworks. Returns list of {path, title, artist}.
    Focuses on paintings and works with large primary images.
    """
    if queries is None:
        queries = [
            ("landscape painting", 11),   # European paintings
            ("landscape", 21),            # Modern art
            ("American landscape", None), # General American
            ("seascape", 11),
            ("still life", 11),
        ]

    tmpdir = Path(tempfile.mkdtemp(prefix="meural_met_"))
    results = []
    seen_ids = set()
    per_query = max(limit // len(queries), 10)

    for query, dept in queries:
        if len(results) >= limit:
            break

        print(f"[met] searching: '{query}' dept={dept}")
        ids = search_artworks(query, department_id=dept, limit=per_query * 3)

        for obj_id in ids:
            if len(results) >= limit:
                break
            if obj_id in seen_ids:
                continue
            seen_ids.add(obj_id)

            try:
                obj = get_object(obj_id)
                img_url = obj.get("primaryImage")
                if not img_url:
                    continue

                # Skip if no large image or clearly not a painting/photo
                obj_type = obj.get("objectName", "").lower()
                if any(skip in obj_type for skip in ["coin", "medal", "vase", "vessel", "armor", "sword"]):
                    continue

                title = obj.get("title", f"Met_{obj_id}")
                artist = obj.get("artistDisplayName", "Unknown")
                safe_title = "".join(c for c in f"{artist}_{title}" if c.isalnum() or c in " _-")[:60]

                print(f"[met] downloading: {safe_title}")
                img_resp = requests.get(img_url, timeout=20, stream=True)
                img_resp.raise_for_status()

                out_path = tmpdir / f"{safe_title}.jpg"
                with open(out_path, "wb") as f:
                    for chunk in img_resp.iter_content(65536):
                        f.write(chunk)

                results.append({
                    "path": out_path,
                    "title": f"{title} — {artist}",
                    "artist": artist,
                    "source": "Met Museum",
                })
                time.sleep(0.3)

            except Exception as e:
                print(f"[met] skipping {obj_id}: {e}")

    print(f"[met] downloaded {len(results)} images")
    return results
