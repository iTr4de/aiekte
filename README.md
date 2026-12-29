# expertwiki

A Karpathy-style LLM wiki plus a small chat model for expert topics. Stdlib-only Python 3.11+.

```
python -m expertwiki init | ingest FILE... | index | search "q" | lint | ask "q" | eval [--llm]
python -m unittest discover tests
```

`ask` and `eval --llm` call any OpenAI-compatible endpoint. Set `LLM_BASE_URL` (default Ollama `http://localhost:11434/v1`), `LLM_MODEL` and `LLM_API_KEY`.

See `AGENTS.md` for the wiki contract and `docs/ROADMAP.md` for the delivery plan.
