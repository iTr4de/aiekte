# Contributing

## Add expert knowledge

One pull request contains:

1. **Sources:** `python -m aiekte ingest paper.pdf --url https://... --license "..." --title "..."`. This records the source in `sources.jsonl`. The file stays in your local `raw/` and is never committed.
2. **A page** in `wiki/`, following [AGENTS.md](AGENTS.md) and linked from `wiki/index.md`.
3. **At least three questions** in `eval/questions.jsonl` that the page should answer.

Before opening it, run:

```
python -m unittest discover tests
python -m aiekte lint
python -m aiekte eval --min-retrieval 0.8 --min-coverage 1.0
```

## Rules

- Write in your own words. Keep quotations short and attributed.
- Submit only what you have the right to share: no employer secrets, client data or personal data.
- AI-assisted drafts are welcome. Say so in the pull request; you are responsible for checking every claim.
- Declare any commercial interest in what you write about.

Code contributions are licensed under Apache-2.0, and wiki and eval contributions under CC BY-SA 4.0.
