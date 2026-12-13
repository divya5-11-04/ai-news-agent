# Groundedness evaluation

`app/grounding.py` has two checks. The hard filter drops key points that don't cite a retrieved article. The soft check gives each surviving point a lexical `support` score: the share of the claim's content words that appear in the cited article's title and snippet. Points scoring below 0.5 are flagged `weak_support`. They are flagged, not dropped.

`groundedness_cases.json` holds 24 hand-written claims over 6 short fictional articles, each labeled supported or unsupported. Unsupported claims are contradictions, fabricated details, wrong entities, or a correct fact that cites the wrong article. Supported claims are near-verbatim or paraphrased.

```bash
cd backend && python -m eval.run_eval
```

## Results (2026-12-13)

| Threshold | Precision | Recall | Accuracy |
|---|---|---|---|
| 0.3 | 0.857 | 0.545 | 0.750 |
| 0.4 | 0.778 | 0.636 | 0.750 |
| **0.5 (used)** | 0.700 | 0.636 | 0.708 |
| 0.6 | 0.714 | 0.909 | 0.792 |
| 0.7 | 0.733 | 1.000 | 0.833 |

Positive class = unsupported claim.

## What this shows

- Word overlap can't detect a **contradiction** that reuses the article's words ("revenue fell 12%" scores 0.5), and it flags honest **paraphrases** ("India's space agency put an imaging satellite into orbit" scores 0.29). That's why the score is surfaced, not used to drop claims.
- 0.7 looks best here, but the set is tiny and these same cases would be used to pick it, so the threshold was not changed.
- The real fix for contradictions is an entailment check (an NLI model, or an LLM judge validated against these labels). It's left out to keep the app free to run and the check deterministic.

## Limits

24 claims, labeled by one person, fictional articles. Treat this as a regression check and a description of failure modes, not a measure of production accuracy.
