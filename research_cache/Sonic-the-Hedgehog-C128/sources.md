# Sonic the Hedgehog C128/C64-mode research sources

Target: approved DB row 10859, title Sonic the Hedgehog, path `/C128/_212617_25_SonicTheHedgehog_v1.2+5_-TRIAD+GP.d81`; DB machine classification `c64`. User notes this is a recent (within 10 years) Sonic release using C128 resources in C64 mode, also requires REU, while playable on stock C64 with reduced resources. Preserve that user-provided distinction.

## Read/retrieved

### C64-Wiki — Sonic the Hedgehog
- URL: https://www.c64-wiki.de/wiki/Sonic_the_Hedgehog
- Cache: `raw/c64-wiki.html`; concise English translation: `text/c64-wiki-de-to-English.txt`
- Retrieved: 2026-11-28
- Usefulness: detailed version/platform context, story, controls overview, power-up/bonus sections, screenshots. Says Andreas Varga's C64 port of the 8-bit Master System version was released at end of 2021; requires REU with minimum 256 KB; C128 in C64 mode has no significant performance issues, and 512 KB REU can preload the whole program. Notes stock palette is 16 colors. The wiki's statement that game is not playable without REU conflicts with user's direct experience; flag as unresolved/version-specific, and follow user's confirmed target-image experience.
- Images referenced in article (href/media paths): `/images/b/b2/SonicTitel.png` (title), `/images/0/06/Sonic0.png`, `/images/d/d8/Sonic3.gif`, `/images/1/16/Sonic2.gif`, `/images/c/c3/Sonic1.gif`, `/images/b/b0/Sonic4.gif`, `/images/a/a5/Sonic5.gif`, `/images/a/a3/Sonic6.gif`, `/images/a/a6/Sonic7.png`. Downloaded via reusable helper into `raw/images/` for possible inspection; these are research assets, not yet copied into help assets.

### YouTube metadata
- Search: `Sonic the Hedgehog C128 Commodore 64 gameplay`
- `https://www.youtube.com/watch?v=zUD_IOOYQSA`: 2021 premiere of C64 port; description (Polish) says REU expansion required. Metadata only; no video downloaded.
- `https://www.youtube.com/watch?v=i9lKXk2kEx0`: description identifies it as a conversion of the Master System version.
- Other C64 longplays found: PAL/NTSC variants, 2021-2022.
- Usefulness: confirms release-era and Master System source; limited.

### Internet Archive
- Query: `Sonic the Hedgehog C64 manual REU`
- Result: no results.

## Reusable script change
`scripts/c64wiki-images.sh` downloads selected images referenced by a cached C64-Wiki HTML page using filename regex; no Pi-side downloads needed.
