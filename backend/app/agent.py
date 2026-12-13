"""
The agent: an LLM orchestrator that decides to call search_news, then writes a
summary grounded in what actually came back. Two model calls, not one - the
first decides *how* to search, the second only gets to make claims it can
trace back to a specific retrieved article.
"""
import json
import logging

from google import genai
from google.genai import types

from .config import settings
from .grounding import filter_grounded
from .tools import search_news

logger = logging.getLogger(__name__)

SEARCH_NEWS_TOOL = types.Tool(
    function_declarations=[
        {
            "name": "search_news",
            "description": (
                "Search for recent news articles about a topic. Returns article "
                "titles, urls, sources, and publish dates."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "A search query refined for news relevance - narrower "
                            "or with synonyms if the raw topic is ambiguous."
                        ),
                    }
                },
                "required": ["query"],
            },
        }
    ]
)

SYNTHESIS_INSTRUCTIONS = """You are a news research agent. You are given a topic and a \
numbered list of retrieved articles. Write a grounded summary using ONLY facts that \
appear in those articles.

Rules:
- Every key point must list the article index/indices it came from - no ungrounded points.
- Paraphrase everything. Never quote more than a few words verbatim from any article.
- If the articles are thin, contradictory, or stale, say so plainly instead of inventing detail.
- Write the response in the requested language when one is provided.

Respond with ONLY valid JSON, no markdown fences, in this exact shape:
{"summary": "...", "key_points": [{"text": "...", "source_indices": [0, 2]}]}
"""


async def run_news_agent(topic: str, language: str | None = None) -> dict:
    client = genai.Client(api_key=settings.gemini_api_key)

    # Step 1 - the agent decides the search query itself. For a single-tool
    # agent this could be hardcoded, but routing it through the model lets it
    # narrow ambiguous topics ("apple" -> "Apple Inc" vs the fruit) instead of
    # us guessing at request time.
    #
    # NOTE: this uses client.aio.models.generate_content (the SDK's native
    # async interface), not client.models.generate_content. The sync method
    # blocks the event loop for the full round-trip of every LLM call, which
    # under FastAPI means one slow Gemini response stalls every other
    # in-flight request on the same worker. The async client avoids that.
    language_hint = f" Respond in {language}." if language else ""
    routing = await client.aio.models.generate_content(
        model=settings.gemini_model,
        contents=f"Find current news about: {topic}{language_hint}",
        config=types.GenerateContentConfig(
            tools=[SEARCH_NEWS_TOOL],
            tool_config=types.ToolConfig(
                function_calling_config=types.FunctionCallingConfig(mode="ANY")
            ),
        ),
    )

    query = topic
    if routing.function_calls:
        query = routing.function_calls[0].args.get("query", topic)

    articles = await search_news(query)
    if not articles:
        return {
            "summary": f'No recent articles turned up for "{topic}". Try a broader or differently worded topic.',
            "key_points": [],
            "sources": [],
        }

    # Step 2 - synthesize, grounded in what was actually retrieved.
    articles_block = "\n".join(
        f"[{i}] {a['title']} — {a['source']} ({a['published_at'] or 'undated'}): {a['snippet']}"
        for i, a in enumerate(articles)
    )
    synthesis = await client.aio.models.generate_content(
        model=settings.gemini_model,
        contents=(
            f"{SYNTHESIS_INSTRUCTIONS}\n\n"
            f"Requested language: {language or 'English'}\n\n"
            f"Topic: {topic}\n\nArticles:\n{articles_block}"
        ),
    )

    raw = (synthesis.text or "").strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        raw = raw[4:] if raw.lower().startswith("json") else raw
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        logger.warning("Synthesis returned invalid JSON for topic %r", topic)
        return {
            "summary": "Articles were found, but a grounded summary couldn't be produced this time. Please try again.",
            "key_points": [],
            "sources": [],
        }

    # Grounding filter (app/grounding.py). A key point survives only if it
    # cites at least one article that was actually retrieved; uncited claims
    # are dropped in code rather than trusting the prompt. Surviving points
    # also carry a lexical support score so weakly supported claims are
    # visible instead of silently trusted.
    grounded, dropped = filter_grounded(parsed.get("key_points", []) if isinstance(parsed, dict) else [], articles)
    if dropped:
        logger.info("Dropped %d uncited key point(s) for topic %r", dropped, topic)
    weak = sum(kp["weak_support"] for kp in grounded)
    if weak:
        logger.info("%d key point(s) weakly supported by cited text for topic %r", weak, topic)

    # Only sources actually cited by a surviving key point make it into the
    # response. Indices are remapped to 1-based positions in that filtered
    # list, which is what the UI shows.
    used = sorted({i for kp in grounded for i in kp["source_indices"]})
    sources = [articles[i] for i in used]
    remap = {orig: pos for pos, orig in enumerate(used, start=1)}
    key_points = [
        {
            "text": kp["text"],
            "source_indices": [remap[i] for i in kp["source_indices"]],
            "support": kp["support"],
            "weak_support": kp["weak_support"],
        }
        for kp in grounded
    ]

    summary = parsed.get("summary", "") if isinstance(parsed, dict) else ""
    if not key_points:
        summary = "The retrieved articles didn't support any claim that could be tied to a source, so nothing is reported."

    return {
        "summary": summary,
        "key_points": key_points,
        "sources": sources,
    }
