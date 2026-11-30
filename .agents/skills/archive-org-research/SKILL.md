---
name: archive-org-research
description: Find and retrieve manuals, OCR text, scans, and software metadata from Internet Archive.
---

# Internet Archive research

Use this skill when researching manuals, instruction booklets, scans, or archived software.

## Required research record

Before reporting findings or authoring XML, create or update:

```text
research_cache/<game>/sources.md
```

Record every Archive.org item searched, useful item URL/file list, retrieval date, and negative results. The user must be able to validate what was found before XML is written.

## Workflow

1. Search the Advanced Search API for exact title, platform, publisher, and manual terms.
2. Inspect item metadata and list available files before downloading anything.
3. Download the files actually used for research into `research_cache/<game>/`; do not rely on a remote URL remaining available.
4. Prefer OCR text or PDF files over screenshots when available.
5. If an item is lending-restricted, use the browser/viewer link and record that limitation rather than bypassing it.
6. Save retrieved research material under `research_cache/<game>/` and record the item URL, file URL, retrieval date, and source title in `sources.md`.
7. Send PDFs through the manual-pdf-consensus skill when OCR quality matters.

Do not place downloaded manuals or OCR artifacts in Git or Raspberry Pi deployment. Use the resulting clean consensus text for help authoring.
