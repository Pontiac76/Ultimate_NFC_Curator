#!/usr/bin/env bash
# Search YouTube for game gameplay videos via yt-dlp-ejs
# Usage: scripts/youtube-search.sh "search query"
# Example: scripts/youtube-search.sh "Paradroid Commodore 64 gameplay"

set -e

if [ $# -lt 1 ]; then
    echo "Usage: $0 <search query>"
    echo "Example: $0 'Paradroid Commodore 64 gameplay'"
    exit 1
fi

QUERY="$1"
NODE_PATH="$(which node 2>/dev/null || echo '')"

if [ -z "$NODE_PATH" ]; then
    echo "ERROR: Node.js not found. Install it or set NODE_PATH."
    echo "Example: NODE_PATH=/usr/bin/node $0 '$QUERY'"
    exit 1
fi

YT_DLP="/tmp/ytd-venv/bin/yt-dlp"
if [ ! -f "$YT_DLP" ]; then
    echo "ERROR: yt-dlp-ejs not found at $YT_DLP"
    echo "Install with: /tmp/ytd-venv/bin/pip install -U yt-dlp-ejs"
    exit 1
fi

echo "=== YouTube search: '$QUERY' ==="
echo

$YT_DLP --js-runtimes node:"$NODE_PATH" --skip-download --print '%(id)s | %(title)s | %(uploader)s | %(upload_date)s' "ytsearch10:$QUERY" 2>/dev/null

COUNT=$(wc -l < <($YT_DLP --js-runtimes node:"$NODE_PATH" --skip-download --print '%(id)s | %(title)s | %(uploader)s | %(upload_date)s' "ytsearch10:$QUERY" 2>/dev/null || true))
echo
echo "=== Found $COUNT results ==="
