---
name: manual-pdf-consensus
description: Extract and consolidate useful text from scanned game manuals using multiple PDF/OCR tools.
---

# Manual PDF consensus

Use this skill for scanned manuals, instruction booklets, and PDFs whose text layer may be incomplete or unreliable.

## Tools

Try the available tools in this order:

1. `pdftotext -layout manual.pdf pdftotext.txt`
2. `ocrmypdf --deskew --rotate-pages manual.pdf manual-ocr.pdf`, then `pdftotext -layout`
3. Render pages with `pdftoppm`, then OCR images with `tesseract`

Install or suggest missing tools only when needed. Never overwrite one extraction with another.

## Required research record

Before reporting findings or authoring XML, keep the raw outputs and the consolidated result in:

```text
research_cache/<game>/
```

Reference the consensus file and relevant source/manual in `sources.md`, so the user can validate the material before XML is written.

## Consensus workflow

- Preserve page markers in every output.
- Split outputs into corresponding pages/paragraphs.
- Compare the outputs and select the clearest sensible wording.
- Normalize obvious OCR substitutions using context: numeric `O` becomes `0`, word fragments are repaired when unambiguous.
- Extract useful gameplay facts, controls, objectives, prices, equipment, and warnings.
- Ignore passwords, account codes, and irrelevant administrative material unless specifically requested.
- Do not record routine OCR mistakes.

Write the useful result to:

```text
research_cache/<game>/manual-consensus.txt
```

If something remains genuinely ambiguous, report the final file and line number so it can be checked manually. The consensus file is the source used for help authoring; raw converter outputs remain available in the cache for later comparison.
