"""
Art Institute of Chicago source — public domain artworks via open API.
No API key required. Images served via IIIF.
"""
import requests
import time
from pathlib import Path
import tempfile

BASE = "https://api.artic.edu/api/v1"
IIIF_BASE = "https://www.artic.edu/iiif/2"

# IIIF image URL: {IIIF_BASE}/{image_id}/full/1920,/0/default.jpg


def search_artworks(query: str = "", limit: int = 50, page: int = 1) -> list[dict]:
    """Search ARTIC for public domain works with images."""
    import json
    # ARTIC requires complex filters via POST or encoded JSON query
    params = {
        "q": query,
        "limit": limit,
        "page": page,
        "fields": "id,title,artist_display,image_id,date_display,medium_display",
    }
    # Use POST with proper Elasticsearch body
    must = [{"multi_match": {"query": query, "fields": ["title", "artist_display", "medium_display", "style_title", "classification_title"]}}] if query else [{"match_all": {}}]
    body = {
        "query": {
            "bool": {
                "must": must,
                "filter": [
                    {"term": {"is_public_domain": True}},
                    {"exists": {"field": "image_id"}},
                ],
            }
        }
    }
    resp = requests.post(
        f"{BASE}/artworks/search",
        params={"limit": limit, "page": page, "fields": "id,title,artist_display,image_id,date_display"},
        json=body,
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    return [a for a in data.get("data", []) if a.get("image_id")]


def download_images(limit: int = 60, queries: list = None) -> list[dict]:
    """
    Fetch and download ARTIC artworks. Returns list of {path, title, artist}.
    """
    if queries is None:
        queries = [
            "impressionist landscape",
            "american landscape painting",
            "seascape ocean",
            "still life flowers",
            "abstract painting",
        ]

    tmpdir = Path(tempfile.mkdtemp(prefix="meural_artic_"))
    results = []
    seen_ids = set()
    per_query = max(limit // len(queries), 8)

    for query in queries:
        if len(results) >= limit:
            break

        print(f"[artic] searching: '{query}'")
        artworks = search_artworks(query, limit=per_query * 2)

        for art in artworks:
            if len(results) >= limit:
                break

            image_id = art.get("image_id")
            art_id = art.get("id")
            if not image_id or art_id in seen_ids:
                continue
            seen_ids.add(art_id)

            title = art.get("title", f"ARTIC_{art_id}")
            artist = art.get("artist_display", "Unknown").split("\n")[0]
            safe_name = "".join(c for c in f"{artist}_{title}" if c.isalnum() or c in " _-")[:60]

            # IIIF URL: request 1920px wide, full height
            img_url = f"{IIIF_BASE}/{image_id}/full/1920,/0/default.jpg"

            try:
                print(f"[artic] downloading: {safe_name}")
                img_resp = requests.get(img_url, timeout=20, stream=True)
                img_resp.raise_for_status()

                out_path = tmpdir / f"{safe_name}.jpg"
                with open(out_path, "wb") as f:
                    for chunk in img_resp.iter_content(65536):
                        f.write(chunk)

                results.append({
                    "path": out_path,
                    "title": f"{title} — {artist}",
                    "artist": artist,
                    "source": "Art Institute of Chicago",
                })
                time.sleep(0.3)

            except Exception as e:
                print(f"[artic] skipping {art_id}: {e}")

    print(f"[artic] downloaded {len(results)} images")
    return results
