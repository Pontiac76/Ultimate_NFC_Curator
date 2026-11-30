---
name: nfc-help-xml-generator
description: Generate and improve XML help files for Ultimate NFC Curator Commodore 64 and 128 images. Use when creating help.xml content, researching a game's title, console, startup instructions, controls, gameplay guidance, screenshots, logos, QR links, or external image resources.
---

# NFC help XML generator

Create or update `help_content/<image-path>/help.xml` for an approved Ultimate NFC Curator image.

## Project purpose

Ultimate NFC Curator is a public-facing NFC library for Commodore software. The visitor taps an NFC card and the curator launches the selected C64 or C128 experience. The external display provides friendly context so the visitor knows what they are about to experience and can get started without needing to understand disks, drives, emulators, loaders, image formats, or the curator's internal tooling.

Help files are for the person holding the NFC card—not for an operator or developer. They should answer: “What is this?” and “What do I do when it appears?” Keep the experience welcoming and immediate: the user has already tapped the card, so never tell them to tap it again as an initial action.

Assume the visitor may never have used a Commodore computer. Explain unfamiliar concepts in plain language: joystick versus keyboard controls, what a title screen is asking for, how to begin, and what the objective means. Do not assume nostalgia, prior knowledge, or familiarity with Commodore conventions.

## Research-first workflow

Do not write or modify `help.xml` immediately when asked to create help. First produce a short research summary for user confirmation.

1. **Always** identify the exact approved image row, title, machine, and path by querying `curator.db` (SQLite) before starting any work. Preserve the path's case exactly; the curator resolves help files by matching the database path on the case-sensitive filesystem. The string at the end of the directory name (e.g., `Qix-72711bb19253.crt`) is an ID from Assembly64 or the source website — **not a file hash**. Never guess, infer, or assume the correct directory from a manifest, a wishlist file, a directory listing, or a previous session. Even if the local filesystem has multiple copies of a game, the database's "Approved" state determines which file the help content must represent. If the database returns multiple candidates, ask the user to confirm which one is the approved image.
2. Read the existing `help.xml` if present. Preserve useful author notes, links, QR entries, external resources, and established page order unless the user asks otherwise.
3. Search for a manual or instruction booklet before relying on generic game knowledge. Archive.org is a strong source for scanned manuals and OCR text. Download/read the manual, not merely the search result title.
4. Perform a surface-level sweep of all known relevant resources: Commodore wikis such as C64-Wiki and C128 references, Lemon64, CSDb, GameBase, Assembly64, Internet Archive, author/publisher pages, contemporary reviews, walkthroughs, and gameplay-video metadata. Read the available content and assess how useful it is; do not rely on a single promising link.
5. Extract concrete facts: the game's purpose, activities/jobs, objectives, scoring or money loop, levels, hazards, items, controls, and what the player actually does. Separate confirmed facts from uncertainty.
6. Create or update `research_cache/<game>/sources.md` and locally cache every source actually read before reporting findings. Save raw HTML, PDFs, images, extracted text, metadata, and clean consensus files locally; record each local filename and every failed retrieval. **For every non-English source, preserve the original-language source and create an English translation at `text/{source-site}-{language}-to-English.txt` during the research phase. Include or point to that translation in the research summary so the user can read and review it before authorizing XML authoring. Do not defer translation until after approval or XML creation.** Check the cache first on later passes and reuse local content instead of repeatedly downloading it. Record every source checked, including sources that provide little or no useful information, with a usefulness assessment. The user must be able to validate what was found.
7. Present only a concise understanding summary to the user: what the game is about, what the player does, and what the help pages would cover. Point to the cache files. Do not include XML yet unless requested.
8. Wait for explicit confirmation or corrections before writing the XML.
9. After confirmation, create/update the XML using the approved facts and validate it. Run `scripts/validate-help.py <help.xml>` as the final post-authoring check. It expands includes using the display parser and checks that each page has renderable regions and local referenced assets exist; it does not restart or interfere with a running display service.
10. Do not modify curator code, display code, database records, or image metadata unless explicitly requested.
11. Write for a visitor who has already tapped the NFC card. Do not mention drives, disks, disk images, mounting, attaching hardware, emulator commands, NFC implementation, database IDs, or help-file mechanics.

## External research skills

Use the focused skills when external content is involved:

- `external-web-research` for general web sources and provenance.
- `archive-org-research` for manuals, scans, OCR, and archived software metadata.
- `manual-pdf-consensus` to compare PDF/OCR outputs and produce clean consolidated text.
- `youtube-metadata-research` for gameplay-video metadata only; never download video files.

Keep research artifacts in `research_cache/<game>/`, outside Git and Raspberry Pi deployment. Record source URLs, retrieval dates, local cached paths, and relevant sections. HTML pages may mutate, so save the retrieved raw page and process the local copy. The XML authoring process consumes locally cached research and clean summaries, not live remote pages.

## Research

Use reliable sources in this order:

1. Documentation bundled with the image or software.
2. Author/publisher/developer pages.
3. Lemon64, Lemon Amiga, CSDb, GameBase, Hall of Light, Internet Archive, Commodore 64 Wiki, Commodore 128 Wiki, and reputable manuals/scans.
4. Search-result snippets only as leads, never as final evidence.

Manuals are preferred over assumptions; Donald Duck's Playground is the model for the required level of research because its manual identifies the four jobs, the matching/sorting activities, the skill levels, the shops, the money handling, and the playground-building goal.

Research enough to provide useful, concise content:

- What the software is and who created it.
- What the visitor is about to see, hear, or do.
- How to begin playing once the experience appears: title-screen key, joystick button, keyboard key, menu choice, or other confirmed action.
- Basic controls and objective, when known.
- Keyboard and joystick setup/use, when confirmed.
- A short historical or technical note.
- A useful official, author, video, or channel URL for a QR code.

For research, search YouTube using the exact title plus the target machine, for example `Attack of the PetSCII Robots Commodore 128`. Also search Google or another web search engine for manuals, reviews, walkthroughs, interviews, and retro-game databases. Assembly64 is an approved project research source; use its website/search/API when available, but verify important details against another source.

Never invent controls, objectives, story details, or startup commands. If the actual play instructions are unknown, say so briefly and leave a curator-facing placeholder or omit the detail. Do not assume that an old game displays instructional text during play: small 8-bit screens usually reserved text for menus, title screens, and status information. Do not substitute emulator or disk-loading instructions. Mark uncertainty in an XML comment or omit it.

## XML conventions

Use UTF-8 XML. Use comments to label pages and explain uncertain or external content.

**Compute shared-include paths relative to the actual `help.xml` directory.** Help folders are not all at the same tree depth: for example, `help_content/A64/P/<image>/help.xml` is one level deeper than `help_content/C128/<image>/help.xml`. Thus their relative paths to `help_content/_global.xml` and palettes differ (`../../../_global.xml` vs `../../_global.xml`). Do not copy include paths between machine/folder layouts without checking. Validate the fully expanded payload (or at minimum confirm included regionsets are present and pages contain regions); a syntactically valid XML file can silently lose all page regions when an include path is wrong.

Use `<textarea>` for multi-line prose. Its content is treated as left-aligned; preserve intentional leading spaces inside CDATA. Do not indent the text inside CDATA unless those spaces are intended to appear on screen.

Example:

```xml
<!-- Page 1: concise description and startup instructions. -->
<page seconds="8">
  <region id="about" x="0" y="20" w="0" h="180" font_size="28">
    <textarea><![CDATA[Description goes here.

How to start:
  LOAD "*",8,1
  RUN]]></textarea>
  </region>
</page>
```

Use these supported elements:

- `<help title="..." source="...">`
- `<qr id="..." data="..." />`
- `<extern><resource id="..." href="..." in_zip="..." save="..." /></extern>`
- `<regionset name="...">` containing a reusable `<region>` template
- `<loadregion name="..." regionid="..." regiontext="..." />` to instantiate a local template
- `<loadregion name="..." regionid="..."> <textarea><![CDATA[Multiline replacement text]]></textarea> </loadregion>` for multiline template content
- `<page seconds="...">`
- `<region ...>`
- `<text ...>single-line text</text>`
- `<textarea>...</textarea>`
- `<image type="png" id="..." ... />` or `<photo id="..." ... />`
- `<qr id="..." ... />`

For a downloaded direct image, omit `in_zip`. For a ZIP member, use forward slashes in `in_zip`, even when the archive was created on Windows.

`regionset` declarations are local to the help file. Shared machine/layout declarations belong in included global XML files. The current convention is to include the palette and global layout first:

```xml
<include file="../../../palette-c64-vice-ntsc.xml" />
<include file="../../../_global.xml" />
```

The global file provides named C64/C128 modes, borders, backgrounds, `C64Title`, `C128Title`, `SubTitle`, and `StandardPage` regionsets. Use those shared regionsets instead of duplicating layout or RGB values in each help file. Use local regionsets for game-specific layouts such as QR pages.

Use them for repeated layouts such as the software title bar, section headings, background frame, standard prose pages, and QR pages. Template placeholders use braces, for example `{regionid}`, `{regiontext}`, `{QRID}`, and `{QRCaption}`. Prefer palette names such as `WHITE`, `BLUE`, `YELLOW`, `LTBLUE`, and `DKGRAY` for `fg` and `bg`; do not put RGB hex values in ordinary help files. Instantiate them with `loadregion`; the display expands them before rendering. A regionset may contain other `loadregion` elements, allowing layouts to be composed recursively. Use child `<text>` or `<textarea>` content on `loadregion` when the replacement is multiline; putting long prose in an XML attribute is discouraged. Keep global conventions in the skill, but keep help-file-specific visual styles in local `regionset` declarations.

## Page layout standard

Use the Robots and A Mind Is Born help files as the current layout model. Start with local regionsets similar to:

```xml
<regionset name="C64Mode">
  <loadregion name="C64Border" />
  <loadregion name="C64Background" />
</regionset>

<regionset name="C64Title">
  <loadregion name="C64Mode" />
  <region id="{regionid}" x="16" y="16" w="-16" h="45"
          font_size="30" fg="#ffffff" bg="#183b66"
          hpos="center" vpos="center">
    <text>{regiontext}</text>
  </region>
</regionset>

<regionset name="SubTitle">
  <region id="{regionid}" x="16" y="60" w="-16" h="45"
          font_size="26" fg="#ffff00" bg="#385b86"
          hpos="center" vpos="center">
    <text>{regiontext}</text>
  </region>
</regionset>
```

For C128 content, use `C128Title`; for C64 content, use `C64Title`. Keep the title at the top of every normal page by loading the appropriate shared title regionset. Load `SubTitle` for the current section. A standard prose regionset should provide the consistent text area, font, margins, and chunk timing. A QR regionset should provide the logo/image, large centered QR area, and bottom caption.

Every normal content page must retain the software title at the top. Under that title, include a distinct section heading describing the current content, such as:

- `About this game`
- `Game Play`
- `Strategy for game play`
- `Keyboard and Joystick`
- `Tips and Objectives`

The title/logo artwork page is the exception: it may use the artwork and title treatment without a separate content heading.

A normal page should look like:

```xml
<page seconds="10">
  <loadregion name="Title" regionid="startup-title" regiontext="Game title" />
  <loadregion name="SubTitle" regionid="section-title" regiontext="About this game" />
  <loadregion name="StandardPage" RegionID="about">
    <textarea><![CDATA[Multiline visitor-facing explanation goes here.]]></textarea>
  </loadregion>
</page>
```

A dedicated QR page should look like:

```xml
<page seconds="10">
  <loadregion name="Title" regionid="startup-title" regiontext="Game title" />
  <loadregion name="QRPage"
              QRID="game-video"
              ImageID="youtube-logo"
              QRCaption="Scan to watch the gameplay video on YouTube." />
</page>
```

The QR page should not share its main area with gameplay prose.

Prefer two to six pages:

1. Title/logo startup page, optionally with artwork.
2. `About this game`.
3. `Game Play` or `How to Begin`.
4. `Strategy for game play` or `Tips and Objectives`.
5. `Keyboard and Joystick`.
6. Optional dedicated QR/resource page.

If keyboard or joystick details are unknown, leave a clearly marked placeholder for the curator author rather than guessing. The NFC tap and launch are already handled by the curator.

Any YouTube video or channel reference should receive its own dedicated QR page, rather than sharing space with gameplay instructions. That page should:

- Keep the software title at the top.
- Put the QR code in the center area and let it fill the available square using `scale="fit"`.
- Put a short caption at the bottom, such as `Scan to watch the gameplay tutorial on YouTube.`
- Include a downloaded service/logo image when an appropriate official asset is available, following the existing `extern` and `photo` conventions.

The NFC tap and launch are already handled by the curator. Do not create pages explaining how to load, boot, mount, attach, insert, or wait for the software. “Tap your NFC card” is not a useful instruction on a help display because the card has already been tapped.

Keep text readable on an 800x480 display. Avoid cramming long prose into one page. Use a `seconds` value for the page hold time and a region `seconds` value only when text should advance in chunks.

Use `scale="fit"` for photos and QR codes. Keep downloaded assets under the XML's normal `extern` declarations; do not manually add generated cache files to the help XML.

## Validation

After writing or editing XML:

```bash
XML_PATH='help_content/.../help.xml' python3 - <<'PY'
import os
import xml.etree.ElementTree as ET
ET.parse(os.environ['XML_PATH'])
print('XML well-formed')
PY
```

Replace the example path with the actual XML path. Also inspect the XML-to-help conversion if available and run `git diff --check`.

Report the sources used, any uncertain claims, and the output path. During the research-first phase, report the sources and understanding summary only; wait for confirmation before writing. Do not commit or push changes unless explicitly requested.
