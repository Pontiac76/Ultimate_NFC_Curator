#!/usr/bin/env bash
# Parse a downloaded C64-Wiki HTML file and extract useful sections
# Usage: scripts/parse-c64wiki.sh [filename]
# Default filename: /tmp/c64wiki.html
# Example: scripts/parse-c64wiki.sh /tmp/paradroid.html

set -e

FILE="${1:-/tmp/c64wiki.html}"

if [ ! -f "$FILE" ]; then
    echo "ERROR: File not found: $FILE"
    echo "Run scripts/c64-wiki.sh first to download it."
    exit 1
fi

echo "=== Parsing: $FILE ==="
echo "File size: $(wc -c < "$FILE") bytes"
echo

# Extract sections with useful content
python3 << 'PYEOF'
import re, html, sys
from pathlib import Path

file_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/tmp/c64wiki.html')
s = file_path.read_text(errors='ignore')

# Interesting section keywords (German + English)
KEYWORDS = [
    'beschreibung', 'description', 'gameplay', 'game play', 'game',
    'hinweise', 'hints', 'tips', 'cheats', 'strategy', 'tactics',
    'object', 'goal', 'objective',
    'steuer', 'controls', 'control', 'bedienung',
    'level', 'screen', 'bild', 'bildschirm',
    'feind', 'enemy', 'gegner', 'opponent',
    'schiff', 'ship', 'schiffe', 'ships',
    'punkt', 'point', 'score', 'ergebnis', 'result',
    'ende', 'end', 'ende', 'finale',
    'trick', 'trick', 'hack', 'pocket', 'cheat',
    'highscore', 'high score', 'leaderboard',
    'version', 'ver', 'release', 'crack', 'copyright',
    'autor', 'author', 'programmer', 'developer',
    'firma', 'company', 'publisher', 'ver', 'version',
    'musik', 'music', 'sound', 'sid',
    'grafik', 'graphic', 'graphics', 'bild',
    'link', 'related', 'see also', 'weblinks',
]

def section_interesting(title_text):
    """Check if a section title is likely useful."""
    t = title_text.lower()
    return any(kw in t for kw in KEYWORDS)

def extract_section(start, s, max_len=4000):
    """Extract text from start position until next section header."""
    next_h = re.search(r'<h[23][^>]*>', s[start:])
    end = start + (next_h.start() if next_h else max_len)
    chunk = s[start:end]
    text = re.sub(r'<[^>]+>', '', chunk)
    text = html.unescape(text)
    text = ' '.join(text.split())
    return text

for m in re.finditer(r'<h[23][^>]*>(.*?)</h[23>]', s, re.S):
    title = ' '.join(html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).split())
    if not section_interesting(title):
        continue

    content = extract_section(m.end(), s)
    if not content or len(content) < 30:
        continue

    print(f'\n## {title}')
    print(f'---')
    print(content[:2000])
    if len(content) > 2000:
        print(f'... ({len(content)} total chars, truncated)')

print('\n=== Done ===')
PYEOF
echo
