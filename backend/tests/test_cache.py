import os
import tempfile

from app.cache import NewsCache


def test_set_then_get_is_case_insensitive():
    with tempfile.TemporaryDirectory() as d:
        cache = NewsCache(os.path.join(d, "test.db"), ttl_hours=24)
        cache.set("Quantum Computing", {"summary": "x", "key_points": [], "sources": []})
        result = cache.get("  quantum computing  ")
        assert result is not None
        assert result["summary"] == "x"


def test_miss_returns_none():
    with tempfile.TemporaryDirectory() as d:
        cache = NewsCache(os.path.join(d, "test.db"))
        assert cache.get("never stored") is None


def test_expired_entry_is_treated_as_a_miss():
    with tempfile.TemporaryDirectory() as d:
        cache = NewsCache(os.path.join(d, "test.db"), ttl_hours=0)
        cache.set("stale topic", {"summary": "old", "key_points": [], "sources": []})
        assert cache.get("stale topic") is None
