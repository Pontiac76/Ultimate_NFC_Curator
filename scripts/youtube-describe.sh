#!/usr/bin/env bash
# Get the description of a YouTube video
# Usage: scripts/youtube-describe.sh <video-id>
# Example: scripts/youtube-describe.sh txpU5actNL0

set -e

if [ $# -lt 1 ]; then
    echo "Usage: $0 <youtube-video-id>"
    echo "Example: $0 txpU5actNL0"
    exit 1
fi

VIDEO_ID="$1"
URL="https://www.youtube.com/watch?v=$VIDEO_ID"

echo "=== Getting description for: $VIDEO_ID ==="
echo "URL: $URL"
echo

python3 -c "
import urllib.request, re, html, sys
url = f'https://www.youtube.com/watch?v={sys.argv[1]}'
r = urllib.request.urlopen(url, timeout=30)
s = r.read().decode('utf8', 'ignore')
desc = re.search(r'<meta[^>]*description[^>]*content=\"([^\"]*)\"', s, re.I)
if desc:
    print(html.unescape(desc.group(1)))
else:
    print('No description found')
" "$VIDEO_ID"

echo
echo "=== Done ==="
