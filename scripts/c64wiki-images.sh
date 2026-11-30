#!/usr/bin/env bash
# Download selected screenshot files from an already cached C64-Wiki HTML page.
# Usage: scripts/c64wiki-images.sh <cached-html> <assets-dir> <name-regex>
# Example: scripts/c64wiki-images.sh research_cache/Sonic/raw/c64-wiki.html help_content/_assets 'SonicTitel|Sonic[0-9]'
set -euo pipefail
if [ "$#" -ne 3 ]; then echo "Usage: $0 <cached-html> <assets-dir> <filename-regex>" >&2; exit 2; fi
python3 - "$1" "$2" "$3" <<'PY'
import re, sys
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import urlopen
html_path, out_dir, pattern = Path(sys.argv[1]), Path(sys.argv[2]), re.compile(sys.argv[3], re.I)
text = html_path.read_text(errors='ignore')
# C64-Wiki image paths are extracted from cached article; only matching names are fetched.
paths = []
for src in re.findall(r'<img[^>]+src="([^"]+)"', text):
    name = Path(src.split('?')[0]).name
    if pattern.search(name) and name not in [Path(p).name for p in paths]: paths.append(src)
if not paths:
    print('No matching images in cached page.')
    raise SystemExit(1)
out_dir.mkdir(parents=True, exist_ok=True)
for src in paths:
    url = urljoin('https://www.c64-wiki.de/', src)
    name = Path(src.split('?')[0]).name
    target = out_dir / name
    if not target.exists(): target.write_bytes(urlopen(url, timeout=20).read())
    print(f'{target} <- {url}')
PY
