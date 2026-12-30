# AIEKTE

**AI-driven Expert Knowledge Transfer Excellence**

An open community where experts turn what they know into cited wiki pages, and into test questions that show whether the knowledge transfers. Inspired by Andrej Karpathy's [LLM Wiki](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) and [nanochat](https://github.com/karpathy/nanochat); not affiliated with either.

**Status: early.** The tooling works; the wiki holds one sample page and three pages on local LLM evaluation, drafted with AI help and waiting for expert review. The first domain is local LLM evaluation and deterministic AI infrastructure. The fine-tuned model and leaderboard are planned, not built.

## Try it

Python 3.11+, no dependencies.

```
python -m aiekte search "wiki pattern"
python -m aiekte lint
python -m aiekte eval
python -m aiekte ask "What is the LLM wiki pattern?"
```

`ask` and `eval --llm` need an OpenAI-compatible endpoint. Set `LLM_BASE_URL` (default: Ollama at `http://localhost:11434/v1`), `LLM_MODEL` and `LLM_API_KEY`.

## Take part

- **Experts:** add a page, its sources and test questions. See [CONTRIBUTING.md](CONTRIBUTING.md).
- **Reviewers:** check a page, or one section, in your field. See [GOVERNANCE.md](GOVERNANCE.md) and the [reviews so far](REVIEWS.md).
- **Other fields:** fork the repo, edit `domain.toml`, and replace `wiki/`, `sources.jsonl` and `eval/`. Delete `reviews.jsonl` if present, then run `python -m aiekte reviews`.

The plan is in [docs/ROADMAP.md](docs/ROADMAP.md).

## Licences

Code: [Apache-2.0](LICENSE). Content in `wiki/` and `eval/`: [CC BY-SA 4.0](LICENSE-CONTENT). Linked sources keep their own terms and are not redistributed here.

## Credits

Pierre Bruynaud | CTO BrightNTech AI<br>
by 7Milestone SAS, Paris, France

Contact: [BrightNTech contact form](https://brightntech.com/contact?app=aiekte&project_intent=custom-other&project_intent_label=AIEKTE)
