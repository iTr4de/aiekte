---
title: Reproducible evaluation of a local model
type: concept
sources: [arxiv-2310.11324, arxiv-2411.00640, thinkingmachines-nondeterminism, ollama-modelfile, joor0x-ollama-temperature-zero]
confidence: low
---
# Reproducible evaluation of a local model

Setting temperature to 0 does not guarantee the same answer twice. A reproducible evaluation also fixes the batch, the prompt format and the software, then records them.

## Why temperature 0 is not enough

Floating-point addition gives slightly different results in a different order. On an inference server, the order can change with the batch size, and the batch size changes with how many requests arrive together. Thinking Machines Lab identifies this as the main reason inference endpoints vary, on CPUs as well as GPUs ([He et al., 2025](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/)).

In their test, 1,000 completions of one prompt at temperature 0 from Qwen3-235B gave 80 distinct texts. All were identical for the first 102 tokens. With kernels designed to ignore batch size, all 1,000 matched. The cost was speed: a separate Qwen3-8B test took 42 seconds instead of 26 with their improved version ([He et al., 2025](https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/)).

## What the seed does

Ollama's documentation says that a fixed `seed` makes the model generate the same text for the same prompt ([Ollama Modelfile reference](https://github.com/ollama/ollama/blob/main/docs/modelfile.mdx)). A seed fixes the random draw. It does not by itself fix the numerical effects described above, so test the claim on your own setup by running the same questions twice.

One developer did, with `llama3.1:8b` on a laptop at temperature 0 and seed 42. Identical requests were sent one after another. The first five answers matched, the sixth told a different story, and the next three returned to the original ([Joor0x, 2026](https://joor0x.github.io/posts/temperature-zero-fixed-seed-different-answers/)). The author did not trace the cause and calls it a counterexample, not a failure rate. It shows that sending requests one at a time is not always enough.

## Prompt format changes scores

Formatting that keeps the meaning can still move results. On LLaMA-2-13B, differences reached 76 accuracy points in few-shot tasks. The best format for one model was only weakly related to the best for another, so one fixed format can favour a model by accident. The authors recommend reporting a range over several plausible formats ([Sclar et al., 2023](https://arxiv.org/abs/2310.11324)).

## Two views on temperature

- **For repeatability:** temperature 0 removes deliberate randomness, which makes debugging and regression checks easier.
- **Against, for measurement:** Miller advises against lowering the temperature just to reduce noise, because it changes the behaviour being measured and can bias the score. He suggests asking each question several times and averaging ([Miller, 2024](https://arxiv.org/abs/2411.00640)).

A practical reading: use temperature 0 for regression checks, and the temperature you will deploy with for quality claims. State which one you used.

## Checklist

This checklist is our recommendation. Record with every score:

1. Model name, file hash and quantization type.
2. Runtime name and version, and hardware.
3. Full prompt template, system message and few-shot examples.
4. Temperature, seed, top-k, top-p, context length and output limit.
5. Number of parallel requests. One at a time removes one source of variation, but does not guarantee identical answers.
6. Question set version, and the raw answers.

Then run the whole set twice. If answers differ, report how many.

## Limits

The batch-size finding comes from large GPU servers. The Ollama example is one person's run. We have not measured how often answers change on a single-user Ollama setup, including on Apple Silicon. That test would be a useful contribution.

## Related

[[concepts/comparing-quantized-models]], [[concepts/benchmark-contamination]]
