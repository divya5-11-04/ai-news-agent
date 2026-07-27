# Relay — an AI news agent

Give it any topic. It searches for current news, reads what comes back, and writes a summary where every claim is tied to a specific, clickable source. No hardcoded topic list, no scraping — an LLM that decides how to search and refuses to state anything it can't ground in a retrieved article.

## Why this exists

Most "AI news" demos are a summarization call bolted onto a search API. This is built as an actual two-step agent:

1. **Routing** — the model reads the topic and decides the search query itself, so an ambiguous topic (e.g. "Apple" the company vs. the fruit) gets narrowed before the search even runs.
2. **Grounded synthesis** — the model gets back real articles and has to attach source indices to every key point. Anything it can't trace to a specific article is dropped before it reaches the response — an uncited "source" isn't grounding anything, so it never makes it into the UI.

Results are cached per topic for 24 hours (SQLite), so "daily digest" behaves like one instead of re-hitting the news API and the LLM on every page load.

## Stack

| Layer | Choice | Why |
|---|---|---|
| Agent / LLM | Gemini 2.5 Flash | Genuine free tier (no card), strong function calling |
| News search | Tavily | Built for agent use cases, free tier, no CORS issues |
| Backend | FastAPI | Async, auto-generated docs at `/docs` |
| Cache | SQLite | Zero setup, plenty for topic-keyed TTL caching |
| Frontend | React + Vite | No UI framework — hand-rolled CSS |
| Tests | pytest, mocked LLM/search calls | Orchestration and citation logic run without live API keys |

## Running it locally

You'll need two free API keys — neither requires a credit card:

- **Gemini** — [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
- **Tavily** — [tavily.com](https://tavily.com)

### Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env   # paste your keys in
uvicorn app.main:app --reload
```

Interactive API docs land at `http://localhost:8000/docs`.

Run the tests:

```bash
pytest -v
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Opens at `http://localhost:5173`.

### Or both at once, with Docker

```bash
cp backend/.env.example backend/.env   # add your keys
docker compose up --build
```

Frontend on `:5173`, backend on `:8000`.

## API

```
POST /api/news
{ "topic": "quantum computing" }
```

Returns a summary, per-point citations, only the sources actually used, and a timestamp. Full schema at `/docs`.

## Design notes

- **Only cited sources are returned.** If the model never references an article in a key point, that article doesn't appear in the response — no decorative "related links."
- **Summaries are paraphrased, not scraped.** The agent is explicitly instructed to never quote more than a few words verbatim from any article.
- **Caching is per-topic with a 24h TTL** — long enough that "daily" is true, short enough not to serve stale data on a fast-moving story.

## Deploying

Backend and frontend are independent services, so they deploy independently too — backend as a Docker web service (Render, Railway, Fly.io all work), frontend as a static site (Vercel, Netlify).

Full step-by-step walkthrough, including connecting the two and troubleshooting, is in [`DEPLOYMENT.md`](./DEPLOYMENT.md).

## What's next

- Scheduled background refresh for saved/watched topics, so digests are waiting rather than generated on request
- Streaming the synthesis step so the summary appears token-by-token instead of all at once
- Swap-in evaluation: log a sample of digests and periodically check citation accuracy against the source articles
