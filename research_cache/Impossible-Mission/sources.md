# Impossible Mission research sources

Surface-level research sweep, re-run and cached locally for:

```text
/A64/I/Impossible_Mission-bcc3aef9a7b4.crt
```

## Locally cached material

- `raw/c64-wiki.html` and `text/c64-wiki.txt`
- `raw/Impossible_Mission_1984_Epyx.pdf`
- `raw/Impossible_Mission_1984_Epyx_djvu.txt`
- `raw/Impossible_Mission_1984_Epyx_djvu.xml`
- `raw/archive-Impossible_Mission_1984_Epyx-metadata.json`
- `raw/archive-impossible_mission_202309-metadata.json`
- `text/youtube-metadata.txt`

`pdftotext`, `ocrmypdf`, and `tesseract` were checked. `pdftotext` is not installed in this environment, so no additional native PDF extraction was produced. The Archive.org OCR text and XML are available for review.

## Sources

- https://www.c64-wiki.de/wiki/Impossible_Mission
  - Retrieved and saved as `raw/c64-wiki.html`; readable extraction saved as `text/c64-wiki.txt`.
  - **Detailed gameplay overview.** Covers the story, objective, nine four-part puzzles, room searching, pocket-computer functions, robots, password assembly, and the final control-room door.
  - Core objective: search rooms and examine objects to collect puzzle pieces, assemble nine password letters, then open the control-room door.

- https://www.c64-wiki.com/wiki/Impossible_Mission
  - **Checked; English article was not available in this pass.**

- https://www.lemon64.com/game/impossible-mission
  - **Checked; HTTP 403.** Failed response was not saved as content because no page was retrieved.

- https://www.gamebase64.com/game.php?id=3370
  - **Checked; HTTP 403.** Failed response was not saved as content because no page was retrieved.

- https://csdb.dk/search/?seinsel=release&search=Impossible+Mission
  - Retrieved and saved as `raw/csdb.html`.
  - **No useful manual/gameplay documentation found in the result.**

- https://www.c64games.de/phpseiten/spieledetail.php?filnummer=3370
  - Retrieved and saved as `raw/c64games.html`.
  - **No useful Impossible Mission details extracted in this pass.**

- https://archive.org/details/Impossible_Mission_1984_Epyx
  - Metadata saved as `raw/archive-Impossible_Mission_1984_Epyx-metadata.json`.
  - Downloaded files saved under `raw/`, including the 2.3 MB PDF, OCR text, and OCR XML.
  - **Useful primary software/manual archive.**

- https://archive.org/details/impossible_mission_202309
  - Metadata saved as `raw/archive-impossible_mission_202309-metadata.json`.
  - **Gameplay archive; metadata lists a screenshot but no manual.**

- YouTube search `Impossible Mission Commodore 64 gameplay`
  - Metadata and descriptions saved as `text/youtube-metadata.txt` using `yt-dlp --skip-download`.
  - **Gameplay references only; no video downloaded.**

## Research conclusion

Impossible Mission is a timed exploration and puzzle game. Agent 4125 searches Professor Elvin Atombender's underground complex, examines objects, avoids robots, collects pieces for nine four-part puzzles, assembles a password, and reaches the control room before the missile countdown expires.
