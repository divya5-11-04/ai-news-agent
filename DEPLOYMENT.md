# Deploying Relay

Backend → **Render** (Docker web service). Frontend → **Vercel** (static site). GitHub sits in between — both platforms deploy straight from the repo. Everything below is free, no credit card required anywhere.

## Before you start

- A GitHub account
- A Render account — [render.com](https://render.com), sign up with GitHub
- A Vercel account — [vercel.com](https://vercel.com), sign up with GitHub
- Your Gemini and Tavily API keys (from the setup step — see `backend/README` if you need to re-fetch them)

---

## Part 1 — Push the code to GitHub

1. Unzip the project. Open a terminal in the `ai-news-agent` folder.
2. Create a new **empty** repo on GitHub: [github.com/new](https://github.com/new) → name it `ai-news-agent` → do **not** check "Add a README" or `.gitignore` (we already have both) → **Create repository**.
3. Push your code:

```bash
cd ai-news-agent
git init
git add .
git commit -m "Initial commit: AI news agent"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/ai-news-agent.git
git push -u origin main
```

Swap in your actual GitHub username. `.env` never gets pushed — it's in `.gitignore` — so your API keys stay local.

---

## Part 2 — Deploy the backend to Render

4. Go to [dashboard.render.com](https://dashboard.render.com) and log in.
5. **New +** → **Web Service**.
6. Connect GitHub if prompted, then select the `ai-news-agent` repo.
7. Configure the service:
   - **Name**: `ai-news-agent-api` (becomes part of your URL — `ai-news-agent-api.onrender.com`)
   - **Root Directory**: `backend`
   - **Language**: Docker (should auto-detect from the Dockerfile — set it manually if it doesn't)
   - **Instance Type**: Free
8. Open **Advanced** → add environment variables:
   - `GEMINI_API_KEY` → your key
   - `TAVILY_API_KEY` → your key
   - `CORS_ORIGINS` → leave at the default for now, you'll update it in Part 4
9. **Create Web Service**. Render builds the image and deploys — watch progress on the **Events** tab, a couple of minutes.
10. Once live, copy the URL from the top of the page (e.g. `https://ai-news-agent-api.onrender.com`). Check `<that-url>/health` → should return `{"status":"ok"}`. Check `<that-url>/docs` → interactive API docs.

> **Free tier note**: this service sleeps after 15 minutes with no traffic. The next request after that takes 30–60 seconds to wake it — expected, not broken. Hit `/health` a minute before demoing it live to warm it up.

---

## Part 3 — Deploy the frontend to Vercel

11. Go to [vercel.com](https://vercel.com) and log in.
12. **Add New** → **Project**.
13. Import the same `ai-news-agent` repo.
14. Configure:
    - **Root Directory** → click Edit, select `frontend`
    - Framework preset should auto-detect as **Vite** — leave the build command (`vite build`) and output directory (`dist`) as detected
15. Open **Environment Variables**, add:
    - `VITE_API_URL` → your Render URL from step 10, no trailing slash (e.g. `https://ai-news-agent-api.onrender.com`)
16. **Deploy** — under a minute.
17. You'll get a URL like `https://ai-news-agent-yourname.vercel.app`. Open it — the page loads, but a search will fail with a CORS error right now. Expected — fixed in the next part.

> Vite bakes environment variables in at **build time**, not runtime. If you change `VITE_API_URL` later, you need to trigger a new deploy for it to take effect — restarting isn't enough.

---

## Part 4 — Connect them

18. Back in Render, open your backend service → **Environment**.
19. Edit `CORS_ORIGINS` to your real Vercel URL from step 16:
    `https://ai-news-agent-yourname.vercel.app`
    You can list more than one, comma-separated, e.g. keep local dev working too: `https://ai-news-agent-yourname.vercel.app,http://localhost:5173`
20. Save. Render redeploys automatically with the new value.

---

## Part 5 — Verify end to end

21. Reopen your Vercel URL.
22. Enter a topic, submit. First request may be slow if the backend was asleep.
23. Confirm: a summary appears, key points carry citation numbers, hovering one highlights the matching source card below.
24. Click a source — it opens the real article in a new tab.

Working end to end means you're deployed. Both platforms auto-redeploy on every `git push` to `main` from here — change code, push, done.

---

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| CORS error in browser console | `CORS_ORIGINS` on Render doesn't exactly match the Vercel URL — check `http` vs `https` and trailing slashes |
| `502` from `/api/news` | Check Render's **Logs** tab — usually a missing/invalid API key, or a free-tier rate limit on Gemini or Tavily |
| Frontend still hits old URL after changing `VITE_API_URL` | Env var changed but no new build was triggered — go to **Deployments** → **Redeploy** |
| Render build fails immediately | Root Directory probably isn't set to `backend`, so Render can't find the Dockerfile |

---

## Optional: staying always-on for a live demo

Free-tier Render sleeps after 15 minutes idle. For an interview or a recruiter call where you want zero delay, Render's Starter tier ($7/month) keeps it always-on — not necessary otherwise, just worth knowing.

Both Render and Vercel also support free custom domains if you have one.

---

That's the full path, GitHub to two live URLs. If anything errors out partway through, paste what you're seeing and we'll sort it together.
