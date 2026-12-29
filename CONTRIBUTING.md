# Contributing

Experts turn what they know into cited wiki pages and test questions.

## One contribution, one pull request
1. A source note in `raw/`: URL, author, licence, date accessed and your own summary. No third-party PDFs or full texts unless the licence allows it.
2. A wiki page that follows `AGENTS.md`, linked from `wiki/index.md`.
3. At least two questions in `eval/questions.jsonl`, with keywords and `source_page`.

Files already in `raw/` are never edited.

## Checks before opening the pull request
```
python -m unittest discover tests
python -m expertwiki lint
python -m expertwiki eval
```

## Review
CI checks format and links. A second expert then checks the substance: every claim traces to a source, disagreements are recorded, nothing is copied from the source text.

## Test answers
Do not put held-out test questions or answers in the repository.

## Licences
By contributing you agree that code is released under Apache-2.0 and content under CC BY-SA 4.0 (`LICENSE-content.md`).
