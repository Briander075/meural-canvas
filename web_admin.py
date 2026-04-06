#!/usr/bin/env python3
"""
Meural Web Admin — simple local browser for image sources.
Run: python3 web_admin.py [--port 8888]
Browse: http://localhost:8888/
"""
import http.server
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse, unquote

LIBRARY = Path(os.path.expanduser('~/meural-library'))
INDEX_FILE = LIBRARY / 'index.json'
PROCESSED_DIR = LIBRARY / 'processed'
CONFIG_FILE = Path(os.path.expanduser('~/meural-pipeline/sources_config.json'))

SOURCE_MAP = {
    'met': 'Metropolitan Museum of Art',
    'artic': 'Art Institute of Chicago',
    'nasa': 'NASA APOD',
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

def save_config(cfg):
    with open(CONFIG_FILE, 'w') as f:
        json.dump(cfg, f, indent=2)

def load_index():
    if INDEX_FILE.exists():
        with open(INDEX_FILE) as f:
            return json.load(f)
    return {}

def clean_text(s):
    """Remove invalid unicode surrogates from a string."""
    if not isinstance(s, str):
        return s
    # Remove lone surrogates (0xD800-0xDFFF)
    return ''.join(c for c in s if not (0xD800 <= ord(c) <= 0xDFFF))

def clean_dict(d):
    """Recursively clean all string values in a dict/list."""
    if isinstance(d, dict):
        return {k: clean_dict(v) for k, v in d.items()}
    if isinstance(d, list):
        return [clean_dict(v) for v in d]
    if isinstance(d, str):
        return clean_text(d)
    return d

def build_source_groups():
    index = load_index()
    config = load_config()
    groups = {name: [] for name in SOURCE_MAP.values()}
    seen = {}
    for hash_id, entry in index.items():
        src = entry.get('source', '')
        src_name = detect_source(src)
        if not src_name:
            continue
        processed = entry.get('processed', '')
        basename = Path(processed).stem if processed else ''
        dedup_key = '_'.join(basename.split('_')[:-1]) if '_' in basename else basename
        if dedup_key in seen:
            continue
        seen[dedup_key] = True
        title = entry.get('title', Path(processed).stem if processed else hash_id)
        groups[src_name].append({
            'hash': hash_id,
            'title': clean_text(title),
            'processed': processed,
            'enabled': config.get(src_name, True),
        })
    return groups

HTML_PAGE = '''<!DOCTYPE html>
<html><head>
<meta charset="utf-8">
<title>Meural Admin</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, sans-serif; background: #111; color: #eee; padding: 20px; }
h1 { font-size: 28px; margin-bottom: 24px; color: #fff; }
.sources { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 16px; margin-bottom: 32px; }
.source-card { background: #1a1a1a; border: 1px solid #333; border-radius: 12px; padding: 20px; transition: border-color 0.2s; position: relative; }
.source-card:hover { border-color: #555; }
.source-card h2 { font-size: 18px; margin-bottom: 4px; cursor: pointer; display: inline; }
.source-card .count { color: #888; font-size: 14px; margin-top: 4px; }
.source-card .toggle { position: absolute; top: 20px; right: 20px; }
.source-card .toggle input { width: 20px; height: 20px; cursor: pointer; }
.source-card.disabled { opacity: 0.4; }
.source-card.disabled h2 { color: #666; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 12px; }
.img-card { background: #1a1a1a; border: 1px solid #333; border-radius: 8px; overflow: hidden; }
.img-card img { width: 100%; height: 160px; object-fit: cover; display: block; }
.img-card .title { padding: 8px 10px; font-size: 13px; color: #ccc; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.back { display: inline-block; margin-bottom: 16px; color: #6cf; text-decoration: none; font-size: 14px; cursor: pointer; }
.back:hover { text-decoration: underline; }
.hidden { display: none; }
.saved { color: #4a4; font-size: 12px; margin-left: 8px; opacity: 0; transition: opacity 0.3s; }
.saved.show { opacity: 1; }
</style>
</head><body>
<h1>Meural Admin <span id="saved" class="saved">saved</span></h1>
<div id="sources" class="sources"></div>
<div id="gallery" class="hidden">
  <a class="back" href="#" onclick="showSources(); return false;">\u2190 All Sources</a>
  <h2 id="gallery-title"></h2><br>
  <div id="gallery-grid" class="grid"></div>
</div>
<script>
const DATA = %DATA%;
const CONFIG = %CONFIG%;

function showSources() {
  document.getElementById('sources').classList.remove('hidden');
  document.getElementById('gallery').classList.add('hidden');
}
function showGallery(name) {
  document.getElementById('sources').classList.add('hidden');
  document.getElementById('gallery').classList.remove('hidden');
  document.getElementById('gallery-title').textContent = name + ' (' + DATA[name].length + ')';
  const grid = document.getElementById('gallery-grid');
  grid.innerHTML = '';
  DATA[name].forEach(item => {
    const card = document.createElement('div');
    card.className = 'img-card';
    const basename = item.processed.split('/').pop();
    const img = document.createElement('img');
    img.src = '/image/' + encodeURIComponent(basename);
    img.alt = item.title;
    img.loading = 'lazy';
    const title = document.createElement('div');
    title.className = 'title';
    title.textContent = item.title;
    title.title = item.title;
    card.appendChild(img);
    card.appendChild(title);
    grid.appendChild(card);
  });
}
function toggleSource(name, checkbox) {
  const card = checkbox.closest('.source-card');
  const enabled = checkbox.checked;
  fetch('/toggle', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({source: name, enabled: enabled}),
  }).then(r => r.json()).then(data => {
    CONFIG[name] = enabled;
    if (enabled) card.classList.remove('disabled');
    else card.classList.add('disabled');
    document.getElementById('saved').classList.add('show');
    setTimeout(() => document.getElementById('saved').classList.remove('show'), 2000);
  });
}
// Build source cards
const sources = document.getElementById('sources');
Object.keys(DATA).sort((a,b) => DATA[b].length - DATA[a].length).forEach(name => {
  const card = document.createElement('div');
  const enabled = CONFIG[name] !== false;
  card.className = 'source-card' + (enabled ? '' : ' disabled');
  const toggle = document.createElement('div');
  toggle.className = 'toggle';
  const cb = document.createElement('input');
  cb.type = 'checkbox';
  cb.checked = enabled;
  cb.onchange = function() { toggleSource(name, this); };
  toggle.appendChild(cb);
  card.appendChild(toggle);
  const h2 = document.createElement('h2');
  h2.textContent = name;
  h2.onclick = () => showGallery(name);
  card.appendChild(h2);
  const count = document.createElement('div');
  count.className = 'count';
  count.textContent = DATA[name].length + ' images';
  card.appendChild(count);
  sources.appendChild(card);
});
</script>
</body></html>'''

class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == '/' or path == '/index.html':
            groups = clean_dict(build_source_groups())
            config = load_config()
            data_json = json.dumps(groups, ensure_ascii=True)
            config_json = json.dumps(config)
            html = HTML_PAGE.replace('%DATA%', data_json)
            html = html.replace('%CONFIG%', config_json)
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(html.encode())

        elif path.startswith('/image/'):
            filename = unquote(path.split('/image/')[1])
            img_path = PROCESSED_DIR / filename
            if img_path.exists() and img_path.suffix in ('.jpg', '.jpeg', '.png'):
                self.send_response(200)
                self.send_header('Content-Type', 'image/jpeg')
                self.end_headers()
                with open(img_path, 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == '/toggle':
            length = int(self.headers.get('Content-Length', 0))
            body = json.loads(self.rfile.read(length))
            source = body.get('source', '')
            enabled = body.get('enabled', True)
            config = load_config()
            config[source] = enabled
            save_config(config)
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'ok': True}).encode())
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == '__main__':
    port = 8888
    if '--port' in sys.argv:
        port = int(sys.argv[sys.argv.index('--port') + 1])

    server = http.server.HTTPServer(('0.0.0.0', port), Handler)
    print(f'[admin] Meural Admin running at http://localhost:{port}/')
    print(f'[admin] Press Ctrl+C to stop.')
    server.serve_forever()
