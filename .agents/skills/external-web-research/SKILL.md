---
name: external-web-research
description: Research external web sources for NFC help authoring while recording provenance and avoiding unnecessary downloads.
---

# External web research

Use this skill when researching game manuals, documentation, reviews, walkthroughs, wiki pages, publisher/developer information, or other web sources for NFC help content.

## Rules

- For Commodore material, always perform a surface-level sweep of known Commodore sources, including C64-Wiki, C128-related wikis, Lemon64, CSDb, GameBase, Assembly64, and reputable platform databases.
- Wikipedia can provide useful context but is **not a substitute for game-specific documentation**. Only use Wikipedia content if it explicitly contains details relevant to the Commodore 64/128 version (e.g., release date, publisher, platform-specific notes). Do not assume Wikipedia content applies to our version without verification.
- Also check Internet Archive, author/publisher pages, manuals, reviews, walkthroughs, and available gameplay metadata.
- Read the useful page content, not just search-result titles or snippets, and judge how much detail each source actually provides.
- Use search results only as leads, not as final evidence.
- Record every source checked—not only useful sources—in a cache provenance file, including the original-language file and translated-English file when applicable. Include the URL, title, retrieval date, local cached filename, relevant section, and a short usefulness assessment such as `detailed gameplay`, `surface overview`, `controls only`, or `no useful information`. If retrieval fails, record the failure and do not pretend the content was locally reviewed.
- **HTTP errors are final results, not invitations to retry.** If a site returns 403, 404, 429, connection timeout, or any other failure, accept it and move on. Do not re-hammer the same URL.
- **DuckDuckGo HTML returns 202 (rate-limited) reliably.** Treat it as unavailable and skip it entirely. Do not retry or wait.
- Do not download video files.
- Keep research artifacts outside Git and outside Raspberry Pi deployment.
- Preserve uncertainty; report only genuinely unresolved or contradictory facts.

## Cache

Use:

```text
research_cache/<game-name>/
  sources.md
  raw/
  text/
  <source-name>.*
```

Every source that is actually read must be saved locally before analysis whenever technically possible. Save HTML pages under `raw/`, extracted readable text under `text/`, PDFs/images under the game directory or `raw/`, and YouTube metadata/transcripts as text. When a source is not English, preserve the original and create an English translation in `text/{source-site}-{language}-to-English.txt` (for example, `c64-wiki-de-to-English.txt`) **during research, before presenting the summary or requesting authorization to author XML**. Include or point to the translation in the research summary so the user can review it first. Never defer translation until after XML approval. `sources.md` must identify the local cached file for every source and record sources that could not be retrieved.

Add the cache directory to `.gitignore` if it is not already ignored.

## Help-file path and includes

Help files are stored beneath `help_content/<database image path>/help.xml`, but image paths can have different directory depths (for example, A64 entries often have an extra category directory compared with C128 entries). Any shared XML include path must be calculated relative to that specific `help.xml` location. Validate include resolution and confirm the expanded pages contain regions; well-formed XML alone does not prove includes loaded.

## Database is the source of truth

**Always query `curator.db` (SQLite) before starting any research or XML authoring.** The database indicates the approved image and its exact path. The string at the end of the directory name (e.g., `Qix-72711bb19253.crt`) is an ID from Assembly64 or the source website — **not a file hash**. Never guess, infer, or assume the correct directory from a manifest, wishlist, directory listing, or previous session. Even if the local filesystem has multiple copies of a game, the database's "Approved" state determines which file the help content must represent. Check the database first, every time.

## Required research record

Before presenting a research summary, create:

```text
research_cache/<game-name>/sources.md
```

Record every source checked, useful links, retrieval date, relevant sections, and notable negative results such as a manual search that found nothing. This file is the user's validation record and must exist before XML authoring begins.

## Output

Produce a concise, clean research summary for the NFC help authoring skill. Include confirmed gameplay facts, controls, startup instructions, objectives, and useful source links. Do not write XML until the user confirms the understanding unless explicitly asked to proceed. The summary must point to the cache files so the user can validate the research.
