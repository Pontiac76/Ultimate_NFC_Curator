#!/usr/bin/env bash
# Fetch a C64-Wiki article and save it to a temp file
# Usage: scripts/c64-wiki.sh "game-name"
# Example: scripts/c64-wiki.sh "Paradroid"
# Note: Use underscores or hyphens as the wiki page uses. Try both if unsure.

set -e

if [ $# -lt 1 ]; then
    echo "Usage: $0 <wiki page name>"
    echo "Example: $0 'Paradroid'"
    echo "         $0 'Pit_Stop'"
    exit 1
fi

GAME="$1"
URL="https://www.c64-wiki.de/wiki/$GAME"

echo "=== Fetching C64-Wiki: $GAME ==="
echo "URL: $URL"
echo

# Try the URL, save to /tmp/c64wiki.html
RESP=$(curl -s -o /tmp/c64wiki.html -w "%{http_code}" --max-time 20 "$URL" 2>/dev/null || echo "000")

if [ "$RESP" != "200" ]; then
    echo "ERROR: HTTP $RESP. Page may not exist. Try a different name."
    echo "Common alternatives:"
    echo "  - Use underscores: $0 '${GAME//_/-}'"
    echo "  - Use hyphens: $0 '${GAME//-/_}'"
    echo "  - Check the exact wiki page name"
    rm -f /tmp/c64wiki.html
    exit 1
fi

SIZE=$(wc -c < /tmp/c64wiki.html)
echo "SUCCESS: HTTP 200, $SIZE bytes saved to /tmp/c64wiki.html"
echo

# Show the page title from the HTML
TITLE=$(python3 -c "
import re, html, sys
s = open('/tmp/c64wiki.html').read()
m = re.search(r'<title>(.*?)</title>', s)
if m: print(html.unescape(m.group(1)))
else: print('(title not found)')
")
echo "Page title: $TITLE"
echo

# Show section headers
echo "=== Section headers ==="
python3 -c "
import re, html, sys
s = open('/tmp/c64wiki.html').read()
for m in re.finditer(r'<h[23][^>]*>(.*?)</h[23>]', s, re.S):
    t = ' '.join(html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).split())
    if t and t not in ['Navigation menu', 'Inhaltsverzeichnis', 'Inhalts']:
        print(f'  > {t}')
"
echo
echo "=== Done ==="
