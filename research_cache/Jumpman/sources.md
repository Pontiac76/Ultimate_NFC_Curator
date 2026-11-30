# Jumpman research sources

Re-run and local cache for:

```text
/A64/J/Jumpman-250899.d64
```

## Locally cached material

- `raw/c64-wiki.html`
- `text/c64-wiki.txt`
- `raw/c64man_jumpman.pdf`
- `raw/c64man_jumpman_djvu.txt`
- `raw/lemon64.html` — not created; HTTP 403
- `raw/gamebase64.html` — not created; HTTP 403
- `raw/csdb.html`
- `text/youtube-metadata.txt`

The manual PDF is available locally. Its OCR text is only 122 bytes and is not a usable transcription. `pdftotext` is not installed in this environment; image-level OCR remains a possible later step.

## Sources

- https://www.c64-wiki.de/wiki/Jumpman
  - Retrieved and saved as `raw/c64-wiki.html`; readable extraction saved as `text/c64-wiki.txt`.
  - **Detailed gameplay and level information.** Covers the 30-level platform game, bombs, enemies, disappearing/falling platforms and ropes, level variants, scoring, lives, speed settings, and rope behavior.
  - Variants: Beginner levels 1–8, Advanced 9–18, Professional 19–30, All Levels, and Random Levels.
  - Starts with 7 lives; extra life at each 10,000 points. Normal bombs are worth 100 points; Grand Puzzle bombs are worth 500.
  - Speed can be selected from 1–8 before entering a level; 1 is fastest and 8 slowest. Jumpman's speed also affects creatures.
  - Green ropes carry Jumpman upward; blue ropes carry him downward. Ropes can also be reached by jumping.

- https://www.c64-wiki.com/wiki/Jumpman
  - **Checked; English article unavailable in this pass.**

- https://archive.org/details/c64man_jumpman
  - PDF downloaded to `raw/c64man_jumpman.pdf`.
  - OCR downloaded to `raw/c64man_jumpman_djvu.txt`.
  - **Primary manual source, but OCR is unusably short/poor.**

- https://www.lemon64.com/game/jumpman
  - **Checked; HTTP 403.** No page retrieved.

- https://www.gamebase64.com/game.php?id=3370
  - **Checked; HTTP 403.** No page retrieved.

- https://csdb.dk/search/?seinsel=release&search=Jumpman
  - Retrieved and saved as `raw/csdb.html`.
  - **No useful original-game documentation found in the result.**

- YouTube search `Jumpman Commodore 64 gameplay`
  - Metadata and descriptions saved as `text/youtube-metadata.txt` using `yt-dlp --skip-download`.
  - **Gameplay references only; no video downloaded.**

## Research conclusion

Jumpman is a 30-level platform game in which the player collects bombs hidden throughout Jupiter's headquarters. Level names often signal the hazards: collecting a bomb may remove ropes, ladders, or platforms, cause parts to fall, or reveal new scenery. Enemies include bats, birds, aliens, robots, and projectiles. The strongest accessible information comes from the German C64-Wiki article; the manual PDF is locally available but its OCR needs image-level processing before it can add reliable detail.

Exact keyboard character mappings remain uncertain and should not be guessed without testing the card.
