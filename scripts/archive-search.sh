#!/usr/bin/env bash
# Search Internet Archive for a game title
# Usage: scripts/archive-search.sh "game title"
# Example: scripts/archive-search.sh "Lode Runner Commodore 64 manual"

set -e

if [ $# -lt 1 ]; then
    echo "Usage: $0 <search query>"
    echo "Example: $0 'Lode Runner Commodore 64 manual'"
    exit 1
fi

QUERY="$1"
ENCODED=$(python3 -c "import urllib.parse; print(urllib.parse.quote('$QUERY'))")

echo "=== Searching Archive.org for: '$QUERY' ==="
echo

python3 -c "
import urllib.request, json, sys
url = f'https://archive.org/advancedsearch.php?q={sys.argv[1]}&fl[]=identifier,title&output=json'
data = json.load(urllib.request.urlopen(url, timeout=20))
docs = data['response']['docs']
if not docs:
    print('No results found.')
    sys.exit(0)
print(f'Found {len(docs)} results:\n')
for i, doc in enumerate(docs[:10], 1):
    print(f'{i}. {doc.get(\"identifier\", \"?\")} | {doc.get(\"title\", \"?\")}')
" "$ENCODED"

echo
echo "=== Done ==="
