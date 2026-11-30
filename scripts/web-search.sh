#!/usr/bin/env bash
# Search the web for game info.
# NOTE: DuckDuckGo HTML returns 202 (rate-limited) almost every time.
# This script is kept for reference but DuckDuckGo should generally be skipped.
# Usage: scripts/web-search.sh "search query"
# Example: scripts/web-search.sh "Qix Commodore 64 game review"

set -e

if [ $# -lt 1 ]; then
    echo "Usage: $0 <search query>"
    echo "Example: $0 'Qix Commodore 64 game review'"
    exit 1
fi

QUERY="$1"
DDG_URL="https://html.duckduckgo.com/html?q=$(python3 -c "import urllib.parse; print(urllib.parse.quote('$QUERY'))")"

echo "=== Web search: '$QUERY' ==="
echo

# Try DuckDuckGo (no JS required)
RESP=$(curl -s -o /tmp/web-search-ddg.html -w "%{http_code}" --max-time 20 "$DDG_URL" 2>/dev/null || echo "000")
if [ "$RESP" = "200" ] && [ -s /tmp/web-search-ddg.html ]; then
    echo "--- DuckDuckGo Results ---"
    python3 -c "
import re, html, sys
with open('/tmp/web-search-ddg.html') as f:
    s = f.read()
# Extract result titles and URLs
for m in re.finditer(r'<a[^>]*href=\"([^\"]+)\"[^>]*>(.*?)</a>', s, re.S):
    href = m.group(1)
    title = ' '.join(html.unescape(re.sub(r'<[^>]+>', '', m.group(2))).split())
    if title and len(title) > 10 and href.startswith('http'):
        print(f'  {title[:80]}')
        print(f'    {href[:120]}')
        print()
"
elif [ "$RESP" = "202" ]; then
    echo "DuckDuckGo rate-limited (202). Waiting 5s..."
    sleep 5
    curl -s -o /tmp/web-search-ddg.html -w "%{http_code}" --max-time 20 "$DDG_URL" 2>/dev/null || echo "000"
    RESP2=$(curl -s -o /dev/null -w "%{http_code}" --max-time 20 "$DDG_URL" 2>/dev/null || echo "000")
    if [ "$RESP2" = "200" ]; then
        echo "Retry succeeded."
        python3 -c "
import re, html
with open('/tmp/web-search-ddg.html') as f:
    s = f.read()
for m in re.finditer(r'<a[^>]*href=\"([^\"]+)\"[^>]*>(.*?)</a>', s, re.S):
    href = m.group(1)
    title = ' '.join(html.unescape(re.sub(r'<[^>]+>', '', m.group(2))).split())
    if title and len(title) > 10 and href.startswith('http'):
        print(f'  {title[:80]}')
        print(f'    {href[:120]}')
        print()
"
    else
        echo "DuckDuckGo still rate-limited."
    fi
else
    echo "DuckDuckGo failed (HTTP $RESP). No results."
fi

echo
echo "=== Done ==="
