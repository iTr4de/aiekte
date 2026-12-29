# Delivery plan

Phases advance on exit criteria, not dates: pace depends on expert reviewers.

| Phase | Deliverables | Exit criteria |
|---|---|---|
| M0 Foundation | Repo, CI, CLI, AGENTS.md, tests | CI green; lint 0 issues |
| M1 Eval set | 150 expert questions with keywords and source pages, split dev/test | Questions reviewed; frozen test split |
| M2 Corpus & wiki | 30–50 sources ingested; concept, entity and source pages | Lint clean; retrieval ≥ 0.8 on dev |
| M3 Chat (RAG) | `ask` over Ollama; baseline scores logged in `eval/results/` | LLM coverage baseline recorded |
| M4 Web UI | Minimal web chat and wiki browser; Fly.io deploy | Deployed; answers cite pages |
| M5 Fine-tune | Wiki→SFT JSONL exporter; nanochat SFT/RL run | Beats M3 baseline on test split |
| M6 Leaderboard | Public eval harness and leaderboard | Reproducible scoring script |

## Branching
`main` should be protected and CI-gated before the first outside contribution. Work happens on `feat/<milestone>-<topic>` branches merged through PRs. Each milestone is tagged `v0.<n>.0`.

## Risks
- Source licensing: record a URL and license for each entry in `sources.jsonl`; `raw/` is never committed.
- Eval leakage: keep test answers outside this public repo and never ingest them into the wiki.
- Wiki drift: lint runs on every PR.
