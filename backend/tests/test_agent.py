from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.agent import run_news_agent


@pytest.mark.asyncio
async def test_no_articles_returns_an_honest_empty_result():
    with patch("app.agent.search_news", new=AsyncMock(return_value=[])), patch(
        "app.agent.genai.Client"
    ) as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client

        mock_call = MagicMock()
        mock_call.args = {"query": "obscure topic"}
        mock_routing_response = MagicMock()
        mock_routing_response.function_calls = [mock_call]
        mock_client.aio.models.generate_content = AsyncMock(return_value=mock_routing_response)

        result = await run_news_agent("an extremely obscure topic")

        assert result["sources"] == []
        assert result["key_points"] == []
        assert "No recent articles" in result["summary"]


@pytest.mark.asyncio
async def test_summary_only_includes_cited_source_indices():
    fake_articles = [
        {"title": "A", "url": "https://a.com", "source": "a.com", "published_at": "2026-08-01", "snippet": "..."},
        {"title": "B", "url": "https://b.com", "source": "b.com", "published_at": "2026-08-02", "snippet": "..."},
    ]
    with patch("app.agent.search_news", new=AsyncMock(return_value=fake_articles)), patch(
        "app.agent.genai.Client"
    ) as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client

        mock_call = MagicMock()
        mock_call.args = {"query": "topic"}
        mock_routing_response = MagicMock()
        mock_routing_response.function_calls = [mock_call]

        mock_synthesis_response = MagicMock()
        mock_synthesis_response.text = (
            '{"summary": "Only article A matters.", '
            '"key_points": [{"text": "Point from A", "source_indices": [0]}]}'
        )

        mock_client.aio.models.generate_content = AsyncMock(
            side_effect=[mock_routing_response, mock_synthesis_response]
        )

        result = await run_news_agent("topic")

        # Article B was never cited, so it should be dropped entirely -
        # only article A survives, remapped to position 1.
        assert len(result["sources"]) == 1
        assert result["sources"][0]["title"] == "A"
        assert result["key_points"][0]["source_indices"] == [1]


@pytest.mark.asyncio
async def test_punjabi_language_is_used_in_model_prompt():
    fake_articles = [
        {"title": "A", "url": "https://a.com", "source": "a.com", "published_at": "2026-08-01", "snippet": "..."}
    ]
    with patch("app.agent.search_news", new=AsyncMock(return_value=fake_articles)), patch(
        "app.agent.genai.Client"
    ) as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client

        mock_call = MagicMock()
        mock_call.args = {"query": "topic"}
        mock_routing_response = MagicMock()
        mock_routing_response.function_calls = [mock_call]

        mock_synthesis_response = MagicMock()
        mock_synthesis_response.text = '{"summary": "ਸਾਰ", "key_points": []}'

        mock_client.aio.models.generate_content = AsyncMock(
            side_effect=[mock_routing_response, mock_synthesis_response]
        )

        await run_news_agent("topic", language="Punjabi")

        prompts = [call.kwargs["contents"] for call in mock_client.aio.models.generate_content.call_args_list]
        assert any("Punjabi" in prompt for prompt in prompts)
