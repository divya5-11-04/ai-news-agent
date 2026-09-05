"""Tests for the API layer: health check, caching short-circuit, and the
rate limit on /api/news (the one endpoint that costs real Gemini/Tavily quota
on a cache miss).
"""
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app, cache, limiter


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    # slowapi keeps limiter state process-wide; reset between tests so one
    # test's requests don't count against the next test's limit.
    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture
def client():
    return TestClient(app)


def test_health_check(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_cached_topic_skips_the_agent_entirely(client):
    cache.set(
        "cached topic",
        {
            "topic": "cached topic",
            "summary": "already have this",
            "key_points": [],
            "sources": [],
            "generated_at": "2026-01-01T00:00:00+00:00",
        },
    )
    with patch("app.main.run_news_agent", new=AsyncMock()) as mock_agent:
        resp = client.post("/api/news", json={"topic": "cached topic"})

    assert resp.status_code == 200
    assert resp.json()["cached"] is True
    mock_agent.assert_not_called()


def test_agent_failure_surfaces_as_a_clean_502(client):
    with patch("app.main.run_news_agent", new=AsyncMock(side_effect=RuntimeError("boom"))):
        resp = client.post("/api/news", json={"topic": "a topic nobody has cached"})

    assert resp.status_code == 502
    assert "boom" in resp.json()["detail"]


def test_eleventh_request_in_a_minute_is_rate_limited(client):
    fake_result = {"summary": "s", "key_points": [], "sources": []}
    with patch("app.main.run_news_agent", new=AsyncMock(return_value=fake_result)):
        for i in range(10):
            resp = client.post("/api/news", json={"topic": f"unique topic {i}"})
            assert resp.status_code == 200, resp.text

        limited = client.post("/api/news", json={"topic": "unique topic 11"})

    assert limited.status_code == 429
