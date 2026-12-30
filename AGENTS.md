# AGENTS.md — wiki maintenance contract

You maintain `wiki/` from the immutable sources in `raw/`. Never edit `raw/`.

## Page format
Every page starts with YAML frontmatter: `title`, `type` (concept|entity|source|analysis), `sources` (list of ids in `sources.jsonl`), `confidence` (high|medium|low; anything above low needs a current whole-page expert review). Max 1200 words. Link pages with `[[folder/slug]]`.

## Operations
- **ingest**: for each new file in `raw/`, write `sources/<slug>.md` (summary, key claims), then create or update affected concept and entity pages. Add new pages to `index.md`. Append one line to `log.md`.
- **query**: answer from wiki pages only, citing `[[slug]]`. File durable answers as `analyses/` pages.
- **lint**: run `python -m aiekte lint` and fix every issue. Then check for contradictions and stale or unsourced claims, and log the gaps.
- **review**: only a maintainer records an expert's review, with that person's permission. Never add, edit or infer one. After changing a page, run `python -m aiekte reviews`.

## Rules
Every claim traces to a source in `sources.jsonl`. Never commit files from `raw/`; it is local only. Write summaries in your own words and keep quotations short. When sources disagree, record both with citations. Do not invent facts. Never publish an email address; link to the contact form in `README.md`.
