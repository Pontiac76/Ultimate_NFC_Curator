#!/usr/bin/env bash
# Full research pipeline for a Commodore game
# Usage: scripts/research-game.sh <game-name> <wiki-page>
# Example: scripts/research-game.sh "Paradroid" "Paradroid"
#          scripts/research-game.sh "Pit Stop" "Pit_Stop"
#
# This script:
#   1. Downloads the C64-Wiki article
#   2. Parses useful sections
#   3. Searches YouTube for gameplay videos
#   4. Searches Archive.org for manuals
#   5. Saves everything to research_cache/<game>/

set -e

if [ $# -lt 2 ]; then
    echo "Usage: $0 <display-name> <wiki-page-name>"
    echo "Example: $0 'Paradroid' 'Paradroid'"
    echo "         $0 'Pit Stop' 'Pit_Stop'"
    exit 1
fi

GAME_NAME="$1"
WIKI_PAGE="$2"
CACHE_DIR="research_cache/$GAME_NAME"

mkdir -p "$CACHE_DIR/raw" "$CACHE_DIR/text"

echo "============================================"
echo "  Research pipeline for: $GAME_NAME"
echo "  Wiki page: $WIKI_PAGE"
echo "  Cache dir: $CACHE_DIR"
echo "============================================"
echo

# Step 1: C64-Wiki
echo -e "\n>>> Step 1: C64-Wiki"
bash "$(dirname "$0")/c64-wiki.sh" "$WIKI_PAGE"
if [ -f /tmp/c64wiki.html ]; then
    cp /tmp/c64wiki.html "$CACHE_DIR/raw/c64-wiki.html"
fi
echo

# Step 2: Parse the wiki article
echo ">>> Step 2: Parse C64-Wiki sections"
bash "$(dirname "$0")/parse-c64wiki.sh" "/tmp/c64wiki.html" 2>/dev/null || echo "(no parse output)"
echo

# Step 3: YouTube search
echo -e "\n>>> Step 3: YouTube search"
YOUTUBE_RESULTS=$(bash "$(dirname "$0")/youtube-search.sh" "$GAME_NAME Commodore 64 gameplay" 2>&1)
echo "$YOUTUBE_RESULTS"

# Step 4: Get descriptions for top 2 videos (skip longplays)
echo -e "\n>>> Step 4: YouTube video descriptions"
for VID in $(echo "$YOUTUBE_RESULTS" | grep '|' | head -2 | awk -F'|' '{print $1}' | tr -d ' '); do
    if [ -n "$VID" ]; then
        echo "--- Video: $VID ---"
        bash "$(dirname "$0")/youtube-describe.sh" "$VID" 2>/dev/null || echo "(failed)"
    fi
done

# Step 4: Archive.org search
echo -e "\n>>> Step 4: Archive.org search"
bash "$(dirname "$0")/archive-search.sh" "$GAME_NAME Commodore 64 manual"
echo

echo "============================================"
echo "  Research complete for: $GAME_NAME"
echo "  Files saved to: $CACHE_DIR/"
echo "============================================"
