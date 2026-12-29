---
title: Comparing quantized models without being fooled by noise
type: concept
sources: [arxiv-2601.14277, arxiv-2407.03211, arxiv-2411.00640]
confidence: low
---
# Comparing quantized models without being fooled by noise

Quantization stores model weights with fewer bits so the model fits in less memory. The question for a local setup is how much quality is lost, and whether your test is large enough to see it.

## One model, many formats

Kurt tested Llama-3.1-8B-Instruct in 13 llama.cpp formats. A selection ([Kurt, 2026](https://arxiv.org/html/2601.14277)):

| Format | Size reduction | GSM8K score | Average of five benchmarks |
|---|---|---|---|
| F16 (reference) | none | 77.63 ± 1.15 | 69.47 |
| Q8_0 | 46.87% | 77.48 ± 1.15 | 69.41 |
| Q5_0 | 65.19% | 79.08 ± 1.12 | 69.92 |
| Q4_K_M | 69.41% | 77.41 ± 1.15 | 69.15 |
| Q3_K_S | 77.23% | 68.31 ± 1.28 | 65.49 |

The ± values are standard errors. Two readings matter:

- **Q3_K_S is a real loss.** It drops 9.32 points on GSM8K, more than five times the combined standard error by our calculation.
- **Q5_0 is not shown to beat the original.** Its 1.45-point gain is smaller than the combined standard error. The author also warns against reading such gains as real.

## Averages can hide damage

A study of multilingual models found that automatic metrics can badly understate the harm. In Japanese, an average drop of 1.7% on automatic tasks matched a 16.0% drop in human ratings on realistic prompts. Languages in non-Latin scripts suffered most, and mathematical reasoning degraded fastest ([Marchisio et al., 2024](https://arxiv.org/abs/2407.03211)).

So test your own language and task. An English average does not answer the question for French legal text, for example.

## How many questions you need

Miller works through an example: detecting a 3-point difference between two models, 80% of the time and with a 5% false-positive rate, takes about 969 independent questions. He concludes that new evaluations should have at least 1,000 ([Miller, 2024](https://arxiv.org/abs/2411.00640)).

Applying his formula and the same assumptions, our calculation gives:

| Questions | Smallest difference reliably detected |
|---|---|
| 150 | about 7.6 points |
| 1,000 | about 3.0 points |

The assumptions are illustrative, so estimate the variance from your own data. The direction holds: a 150-question set can catch a broken model, not rank two good ones.

## Compare question by question

When both models answer the same questions, analyse the difference on each question instead of comparing two averages. This usually lowers the uncertainty at no extra cost, because models tend to find the same questions hard. If questions come in related groups, such as several on one text, use clustered standard errors ([Miller, 2024](https://arxiv.org/abs/2411.00640)).

## Choosing a format

This is our recommendation, based on the results above:

1. Start with Q4_K_M or a 5-bit format if memory is tight.
2. Treat the smallest 3-bit formats as a last resort, and test reasoning tasks first.
3. Report the paired difference and its standard error, not only the two scores.
4. If the difference is within the noise, say so and choose on memory and speed.

## Limits

The format table covers one 8B model on English benchmarks. Smaller models, other languages and long documents may behave differently.

## Related

[[concepts/reproducible-local-evaluation]], [[concepts/benchmark-contamination]]
