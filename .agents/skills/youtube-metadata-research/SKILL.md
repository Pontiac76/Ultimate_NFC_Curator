---
name: youtube-metadata-research
description: Research gameplay videos using YouTube metadata without downloading video files.
---

# YouTube metadata research

Use this skill when gameplay videos are useful for confirming controls, game flow, screens, or stage objectives.

## Strict download policy

Never download video files. Use `yt-dlp` only with download disabled, for example:

```bash
yt-dlp --skip-download --print '%(id)s | %(title)s | %(uploader)s | %(upload_date)s' 'ytsearch10:<title> <machine>'
```

Descriptions and available text transcripts may be retrieved when useful, but avoid pulling large media or unnecessary content.

## Required research record

Before reporting findings or authoring XML, create or update:

```text
research_cache/<game>/sources.md
research_cache/<game>/youtube-metadata.txt
```

These files let the user validate what was found. Record useful descriptions, chapter markers, linked sources, and negative results. Never leave the research only in chat.

## Workflow

1. Search using the exact title and target machine.
2. Treat gameplay videos primarily as surface-level evidence unless descriptions, chapters, transcripts, or linked written material provide deeper detail.
3. Save the retrieved description, metadata, chapter markers, and any permitted transcript locally in `research_cache/<game>/raw/` or `text/`; never depend on the live YouTube page later.
4. Record video URL, title, channel, date, local cached filename, and description in `research_cache/<game>/youtube-metadata.txt` and reference it from `sources.md`.
5. Inspect descriptions for useful links, especially Internet Archive, manuals, source repositories, and publisher pages.
6. Follow linked Archive.org items with the archive-org-research skill and perform a quick metadata/file listing pass; do not download video files.
7. Use metadata/transcripts only to confirm gameplay facts; do not treat commentary as authoritative when it conflicts with a manual.
8. Cross-check controls and objectives against manuals or another reliable source.
9. Report meaningful uncertainty, but do not document routine metadata or OCR failures.

No video files belong in Git, the research cache, or Raspberry Pi deployment.
