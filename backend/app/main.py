"""FastAPI app: one real endpoint, a health check, and CORS for the frontend."""
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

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

# Rate limiting: /api/news triggers paid-adjacent Gemini + Tavily calls on a
# cache miss, so it's the one endpoint that needs a ceiling on abuse - without
# this, anyone can script requests for novel topics and burn through the
# Gemini/Tavily free-tier quota (or a paid bill) in minutes. Keyed by client
# IP; swap for a user/API-key identity if auth is ever added.
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

cache = NewsCache(settings.cache_db_path, settings.cache_ttl_hours)

@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")
@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/news", response_model=NewsDigest)
@limiter.limit("10/minute")
async def get_news(request: Request, req: NewsRequest) -> NewsDigest:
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
