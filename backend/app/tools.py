"""The one tool the agent can call: live news search via Tavily."""
import httpx

from .config import settings

TAVILY_URL = "https://api.tavily.com/search"


async def search_news(query: str, max_results: int = 6) -> list[dict]:
    """Search for recent news articles on a topic. Returns title, url, source, date, snippet."""
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            TAVILY_URL,
            json={
                "api_key": settings.tavily_api_key,
                "query": query,
                "topic": "news",
                "search_depth": "basic",
                "max_results": max_results,
                "days": 3,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    articles = []
    for r in data.get("results", []):
        url = r.get("url", "")
        domain = url.split("/")[2] if url.count("/") >= 2 else url
        articles.append(
            {
                "title": r.get("title", "Untitled"),
                "url": url,
                "source": domain,
                "published_at": r.get("published_date"),
                "snippet": (r.get("content") or "")[:500],
            }
        )
    return articles
