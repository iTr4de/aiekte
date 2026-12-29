# Delivery plan

| Phase | Weeks | Deliverables | Exit criteria |
|---|---|---|---|
| M0 Foundation | 1 | Repo, CI, CLI, AGENTS.md, tests | CI green; lint 0 issues |
| M1 Eval set | 1–2 | 150 expert questions with keywords and source pages, split dev/test | Questions reviewed; frozen test split |
| M2 Corpus & wiki | 2–4 | 30–50 sources ingested; concept, entity and source pages | Lint clean; retrieval ≥ 0.8 on dev |
| M3 Chat (RAG) | 4–5 | `ask` over Ollama; baseline scores logged in `eval/results/` | LLM coverage baseline recorded |
| M4 Web UI | 5–6 | Minimal web chat and wiki browser; Fly.io deploy | Deployed; answers cite pages |
| M5 Fine-tune | 6–9 | Wiki→SFT JSONL exporter; nanochat SFT/RL run | Beats M3 baseline on test split |
| M6 Leaderboard | 9–10 | Public eval harness and leaderboard | Reproducible scoring script |

## Branching
`main` is protected and CI-gated. Work happens on `feat/<milestone>-<topic>` branches merged through PRs. Each milestone is tagged `v0.<n>.0`.

## Risks
- Source licensing: track a license for each file in `raw/`.
- Eval leakage: never ingest test-split answers into the wiki.
- Wiki drift: lint runs on every PR.
