# The Owner's Reset — KDP book package

A research-backed, undated coaching guide + workbook for business owners, ready for Amazon KDP (paperback + Kindle).

- `dist/` — upload-ready files (print PDF, cover PDF, Kindle EPUB, eBook cover JPG, editable DOCX)
- `KDP-LISTING-KIT.md` — title, description, keywords, categories, pricing, AI disclosure, upload checklist
- `manuscript/` — the book text (Markdown)
- `build/` — build scripts and styles; `build/config.py` holds title, author name, etc.
- `fonts/` — Literata, Fraunces, Inter (SIL Open Font License; licenses included)

Rebuild everything after edits:

    python3 build/build.py

Requires pandoc, python-docx, pypdf, Node + Playwright (Chromium).
