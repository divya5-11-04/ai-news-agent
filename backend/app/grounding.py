"""
Grounding checks for synthesized key points.

Two layers:

1. ``filter_grounded`` (hard rule): a key point survives only if it cites at
   least one article index that was actually retrieved. This catches uncited
   and hallucinated-index claims.

2. ``support_score`` (soft signal): how many of the claim's content words
   appear in the title + snippet of the articles it cites. A valid index does
   not prove the article says what the claim says; this score is a cheap,
   deterministic proxy for that. It is lexical, so a faithful paraphrase can
   score low; that's why low scores are flagged, not dropped. See
   ``eval/README.md`` for how well it separates supported from unsupported
   claims on a labeled set.
"""
import re

STOPWORDS = frozenset(
    """a an and are as at be been but by for from has have he her his in into is it its
    of on or that the their them they this to was were will with which who would after
    over than also more most new said says about amid while""".split()
)

WEAK_SUPPORT_THRESHOLD = 0.5


def _content_words(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower())
    return {w for w in words if w.isdigit() or (len(w) > 2 and w not in STOPWORDS)}


def support_score(claim: str, cited_articles: list[dict]) -> float:
    """Fraction of the claim's content words found in the cited articles (0..1)."""
    claim_words = _content_words(claim)
    if not claim_words:
        return 0.0
    evidence = set()
    for a in cited_articles:
        evidence |= _content_words(f"{a.get('title', '')} {a.get('snippet', '')}")
    return round(len(claim_words & evidence) / len(claim_words), 3)


def filter_grounded(key_points: list[dict], articles: list[dict]) -> tuple[list[dict], int]:
    """Keep key points that cite at least one retrieved article.

    Returns (grounded_points, dropped_count). Each surviving point gets
    sorted, de-duplicated, in-range ``source_indices`` plus a ``support`` score
    and a ``weak_support`` flag.
    """
    n = len(articles)
    grounded = []
    for kp in key_points:
        if not isinstance(kp, dict):
            continue
        text = str(kp.get("text", "")).strip()
        raw = kp.get("source_indices", [])
        if not isinstance(raw, list):
            raw = []
        valid = sorted({i for i in raw if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < n})
        if not (valid and text):
            continue
        score = support_score(text, [articles[i] for i in valid])
        grounded.append(
            {
                "text": text,
                "source_indices": valid,
                "support": score,
                "weak_support": score < WEAK_SUPPORT_THRESHOLD,
            }
        )
    return grounded, len(key_points) - len(grounded)
