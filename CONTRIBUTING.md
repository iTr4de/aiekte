# Contributing

## Add expert knowledge

One pull request contains:

1. **Sources:** `python -m aiekte ingest paper.pdf --url https://... --license "..." --title "..."`. This records the source in `sources.jsonl`. The file stays in your local `raw/` and is never committed.
2. **A page** in `wiki/`, following [AGENTS.md](AGENTS.md) and linked from `wiki/index.md`.
3. **At least three questions** in `eval/questions.jsonl` that the page should answer.

Before opening it, run:

```
python -m aiekte reviews
python -m unittest discover tests
python -m aiekte lint
python -m aiekte eval --min-retrieval 0.8 --min-coverage 1.0
```

## Record an expert review

An expert can review a whole page or one section, by any channel. A maintainer then records it, before editing the page:

```
python -m aiekte review concepts/my-page --section "Section title" \
  --reviewer "Name" --interest "author of the cited study" \
  --source source-id --version v2 --permission 2026-12-31
```

- `--permission` is the date the person agreed to be named publicly. Without it, do not record the review here.
- `--interest` is any link to the subject, including having written the source. Write `none declared` if there is none.
- Leave out `--section` only if the person checked the whole page. Use `--result changes-requested` if they found a problem.
- Add `--on YYYY-MM-DD` if the review happened on an earlier day, and only if the text has not changed since.

The review appears in [REVIEWS.md](REVIEWS.md) and is marked outdated when the text it covers changes.

## Rules

- Write in your own words. Keep quotations short and attributed.
- Submit only what you have the right to share: no employer secrets, client data or personal data.
- AI-assisted drafts are welcome. Say so in the pull request; you are responsible for checking every claim.
- Declare any commercial interest in what you write about.

Code contributions are licensed under Apache-2.0, and wiki and eval contributions under CC BY-SA 4.0.
