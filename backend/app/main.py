"""FastAPI app: one real endpoint, a health check, and CORS for the frontend."""
from datetime import datetime, timezone
from fastapi.responses import RedirectResponse
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .agent import run_news_agent
from .cache import NewsCache
from .config import settings
from .models import NewsDigest, NewsRequest

app = FastAPI(
    title="AI News Agent",
    description="Give it any topic, get a sourced, cached daily digest.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

cache = NewsCache(settings.cache_db_path, settings.cache_ttl_hours)

@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")
@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/news", response_model=NewsDigest)
async def get_news(req: NewsRequest) -> NewsDigest:
    topic = req.topic.strip()

    cached = cache.get(topic)
    if cached:
        return NewsDigest(**cached, cached=True)

    try:
        result = await run_news_agent(topic, language=req.language)
    except Exception as exc:  # surface any agent/API failure as a clean 502
        raise HTTPException(status_code=502, detail=f"Agent failed: {exc}") from exc

    generated_at = datetime.now(timezone.utc)
    digest = {
        "topic": topic,
        "summary": result["summary"],
        "key_points": result["key_points"],
        "sources": result["sources"],
        "generated_at": generated_at,
    }
    cache.set(topic, {**digest, "generated_at": generated_at.isoformat()})
    return NewsDigest(**digest, cached=False)
