# Irvington Village Board Records Archive

An unofficial, volunteer-run, full-text-searchable archive of public records of the Board of Trustees, Village of Irvington, NY. Not affiliated with the Village.

**Website:** https://irvington-records.github.io/village-archive/

- `data/catalog.jsonl`: one JSON object per record: `id`, `kind` (minutes, agenda, packet, video), `date`, `title`, `url` (the official original), `text` (path under `data/text/`).
- `data/text/`: extracted text. `[page N]` marks PDF pages; `[hh:mm:ss]` marks video time. Transcripts are YouTube's automatic captions and scanned pages are OCR, so check the original before quoting.

Personal email addresses and phone numbers are redacted. To report anything that shouldn't be here, please open an issue.

Build: `python3 build/build.py && npx -y pagefind@1.3.0 --site site`. GitHub Actions does this on every push to `main`.
