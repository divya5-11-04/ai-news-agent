"""
Evaluate the lexical support score on hand-labeled claims.

    python -m eval.run_eval            (from backend/)

Treats "weak_support" as a prediction of "unsupported" and reports precision,
recall and accuracy at the current threshold, plus a threshold sweep and the
per-case misses. No API keys, no network: it only exercises app/grounding.py.
"""
import json
from pathlib import Path

from app.grounding import WEAK_SUPPORT_THRESHOLD, support_score

DATA = Path(__file__).with_name("groundedness_cases.json")


def evaluate(threshold: float, cases: list[dict], articles: dict) -> dict:
    tp = fp = tn = fn = 0
    misses = []
    for c in cases:
        cited = [articles[c["topic"]][i] for i in c["source_indices"]]
        score = support_score(c["claim"], cited)
        flagged = score < threshold  # predicted unsupported
        unsupported = not c["supported"]
        if flagged and unsupported:
            tp += 1
        elif flagged and not unsupported:
            fp += 1
            misses.append((c, score, "false alarm"))
        elif not flagged and unsupported:
            fn += 1
            misses.append((c, score, "missed"))
        else:
            tn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {
        "threshold": threshold,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "accuracy": round((tp + tn) / len(cases), 3),
        "misses": misses,
    }


def main() -> None:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    cases, articles = data["cases"], data["articles"]
    n_unsup = sum(not c["supported"] for c in cases)
    print(f"{len(cases)} labeled claims ({n_unsup} unsupported)\n")
    print("threshold  precision  recall  accuracy   (positive class = unsupported)")
    for t in (0.3, 0.4, 0.5, 0.6, 0.7):
        r = evaluate(t, cases, articles)
        mark = "  <- current" if t == WEAK_SUPPORT_THRESHOLD else ""
        print(f"   {t:.1f}       {r['precision']:.3f}    {r['recall']:.3f}    {r['accuracy']:.3f}{mark}")
    r = evaluate(WEAK_SUPPORT_THRESHOLD, cases, articles)
    print(f"\nErrors at threshold {WEAK_SUPPORT_THRESHOLD}:")
    for c, score, why in r["misses"]:
        print(f"  [{why}] score={score:.2f} ({c['kind']}): {c['claim']}")


if __name__ == "__main__":
    main()
